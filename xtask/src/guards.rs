//! Checks that rustc, clippy and cargo-deny cannot make.

mod held_by;

use std::path::Path;

use anyhow::{Context, Result};
use serde_json::Value;

use crate::repo;

/// One rule. `check` returns every violation, each with its fix.
pub struct Guard {
    pub name: &'static str,
    pub check: fn(&Path, Option<&str>) -> Result<Vec<String>>,
}

/// Every guard, in the order it runs.
pub const ALL: &[Guard] = &[
    Guard {
        name: "layers",
        check: layers,
    },
    Guard {
        name: "live-desktop",
        check: live_desktop,
    },
    Guard {
        name: "module-size",
        check: module_size,
    },
    Guard {
        name: "held-by",
        check: held_by::check,
    },
    Guard {
        name: "test-ratchet",
        check: test_ratchet,
    },
];

/// Crates a `-core` crate must not use: they reach the desktop, a terminal or a window.
const OUTSIDE_WORLD: &[&str] = &["clap", "gtk4", "iced", "nvml-wrapper", "ratatui", "zbus"];

/// Programs and connections that change the running desktop session.
const DESKTOP_CALLS: &[&str] = &[
    "Command::new(\"gsettings\")",
    "Command::new(\"loginctl\")",
    "Command::new(\"pactl\")",
    "Command::new(\"powerprofilesctl\")",
    "Command::new(\"systemctl\")",
    "Command::new(\"systemd-run\")",
    "Command::new(\"wpctl\")",
    "Connection::session()",
    "Connection::system()",
];

const MAX_LINES: usize = 400;

fn layers(root: &Path, _base: Option<&str>) -> Result<Vec<String>> {
    let text = repo::output(
        root,
        "cargo",
        &[
            "metadata",
            "--no-deps",
            "--offline",
            "--format-version",
            "1",
        ],
    )?;
    let metadata: Value = serde_json::from_str(&text)?;
    let packages = metadata["packages"].as_array().context("no packages")?;
    let mut problems = Vec::new();
    for package in packages {
        let name = package["name"].as_str().context("package without a name")?;
        if !name.ends_with("-core") {
            continue;
        }
        for dependency in package["dependencies"].as_array().into_iter().flatten() {
            let used = dependency["name"].as_str().unwrap_or_default();
            let is_local = !dependency["path"].is_null();
            if OUTSIDE_WORLD.contains(&used) || (is_local && !used.ends_with("-core")) {
                problems.push(format!(
                    "{name} depends on {used}; put that code in an adapter outside the core crate"
                ));
            }
        }
    }
    Ok(problems)
}

fn live_desktop(root: &Path, _base: Option<&str>) -> Result<Vec<String>> {
    let mut problems = Vec::new();
    for (path, text) in repo::rust_files(root)? {
        let is_adapter = path.components().any(|part| part.as_os_str() == "adapters");
        if !path.starts_with("crates") || is_adapter {
            continue;
        }
        for (index, line) in text.lines().enumerate() {
            if DESKTOP_CALLS.iter().any(|call| line.contains(call)) {
                problems.push(format!(
                    "{}:{} reaches the live desktop; move it to an `adapters` module and use a fake in tests",
                    path.display(),
                    index + 1
                ));
            }
        }
    }
    Ok(problems)
}

fn module_size(root: &Path, _base: Option<&str>) -> Result<Vec<String>> {
    Ok(repo::rust_files(root)?
        .into_iter()
        .map(|(path, text)| (path, text.lines().count()))
        .filter(|(_, lines)| *lines > MAX_LINES)
        .map(|(path, lines)| {
            format!(
                "{} has {lines} lines, over the limit of {MAX_LINES}; split it by responsibility",
                path.display()
            )
        })
        .collect())
}

fn test_ratchet(root: &Path, base: Option<&str>) -> Result<Vec<String>> {
    let Some(base) = base else {
        return Ok(Vec::new());
    };
    let now: usize = repo::rust_files(root)?
        .iter()
        .map(|(_, text)| count_tests(text))
        .sum();
    let mut before = 0;
    for path in repo::output(root, "git", &["ls-tree", "-r", "--name-only", base])?.lines() {
        if Path::new(path).extension().is_some_and(|ext| ext == "rs") {
            let spec = format!("{base}:{path}");
            before += count_tests(&repo::output(root, "git", &["show", &spec])?);
        }
    }
    if now >= before {
        return Ok(Vec::new());
    }
    Ok(vec![format!(
        "{now} tests, but {base} has {before}; restore the missing tests"
    )])
}

/// Counts test attributes, including `#[tokio::test]`. An ignored test does not count.
fn count_tests(text: &str) -> usize {
    let attributes = |prefix: &str| {
        text.lines()
            .map(str::trim)
            .filter(|line| line.starts_with(prefix))
            .count()
    };
    let tests = attributes("#[test]") + attributes("#[tokio::test");
    tests.saturating_sub(attributes("#[ignore"))
}

#[cfg(test)]
mod tests {
    use super::count_tests;

    #[test]
    fn counts_plain_and_async_tests() {
        let text = "    #[test]\n    fn a() {}\n#[tokio::test(flavor = \"x\")]\nasync fn b() {}\n";
        assert_eq!(count_tests(text), 2);
    }

    #[test]
    fn ignoring_a_test_lowers_the_count() {
        assert_eq!(count_tests("#[test]\n#[ignore = \"slow\"]\nfn a() {}\n"), 0);
    }

    #[test]
    fn a_mention_in_a_comment_is_not_a_test() {
        assert_eq!(count_tests("// add #[test] here\n"), 0);
    }
}
