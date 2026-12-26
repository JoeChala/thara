//! Every guideline section must name something real that enforces it.

use std::{fs, path::Path};

use anyhow::Result;

use crate::repo;

pub fn check(root: &Path, _base: Option<&str>) -> Result<Vec<String>> {
    let mut problems = Vec::new();
    for path in repo::files(root)? {
        let is_guideline =
            path.starts_with("docs/guidelines") && path.extension().is_some_and(|ext| ext == "md");
        if !is_guideline {
            continue;
        }
        let text = fs::read_to_string(root.join(&path))?;
        for section in text.split("\n## ").skip(1) {
            let title = section.lines().next().unwrap_or_default();
            let place = format!("{} section \"{title}\"", path.display());
            let Some(line) = section.lines().find(|line| line.starts_with("Held by:")) else {
                problems.push(format!("{place} has no `Held by:` line; name its enforcer"));
                continue;
            };
            let names: Vec<&str> = line.split('`').skip(1).step_by(2).collect();
            if names.is_empty() {
                problems.push(format!("{place} names no enforcer in backticks"));
            }
            for name in names {
                if !exists(root, name)? {
                    problems.push(format!("{place} names `{name}`, which does not exist"));
                }
            }
        }
    }
    Ok(problems)
}

fn exists(root: &Path, enforcer: &str) -> Result<bool> {
    let read = |file: &str| fs::read_to_string(root.join(file));
    let Some((kind, name)) = enforcer.split_once(':') else {
        return Ok(false);
    };
    Ok(match kind {
        "guard" => super::ALL.iter().any(|guard| guard.name == name),
        "lint" => has_key(&read("Cargo.toml")?, name) || has_key(&read("clippy.toml")?, name),
        "just" => read("justfile")?
            .lines()
            .any(|line| line.split([' ', ':']).next() == Some(name)),
        "hook" => root.join(".claude/hooks").join(name).is_file(),
        "review" => root.join(format!(".claude/agents/{name}.md")).is_file(),
        _ => false,
    })
}

fn has_key(toml: &str, key: &str) -> bool {
    toml.lines().any(|line| {
        line.split_once('=')
            .is_some_and(|(left, _)| left.trim() == key)
    })
}

#[cfg(test)]
mod tests {
    use super::has_key;

    #[test]
    fn a_key_must_match_whole() {
        assert!(has_key("unwrap_used = \"warn\"", "unwrap_used"));
        assert!(!has_key("unwrap_used = \"warn\"", "unwrap"));
    }
}
