//! Reading the repository through git and cargo.

use std::{
    path::{Path, PathBuf},
    process::Command,
};

use anyhow::{Context, Result, bail};

/// Runs a program in `root` and returns its standard output.
pub fn output(root: &Path, program: &str, args: &[&str]) -> Result<String> {
    let out = Command::new(program)
        .args(args)
        .current_dir(root)
        .output()
        .with_context(|| format!("could not start {program}"))?;
    if !out.status.success() {
        bail!(
            "{program} {} failed: {}",
            args.join(" "),
            String::from_utf8_lossy(&out.stderr).trim()
        );
    }
    String::from_utf8(out.stdout).context("output was not UTF-8")
}

/// Tracked and new files that still exist, relative to `root`.
pub fn files(root: &Path) -> Result<Vec<PathBuf>> {
    let listed = output(
        root,
        "git",
        &[
            "ls-files",
            "-z",
            "--cached",
            "--others",
            "--exclude-standard",
        ],
    )?;
    let mut found: Vec<PathBuf> = listed
        .split('\0')
        .filter(|name| !name.is_empty())
        .map(PathBuf::from)
        .filter(|path| root.join(path).is_file())
        .collect();
    found.sort();
    found.dedup();
    Ok(found)
}

/// Rust files, each with its text.
pub fn rust_files(root: &Path) -> Result<Vec<(PathBuf, String)>> {
    files(root)?
        .into_iter()
        .filter(|path| path.extension().is_some_and(|ext| ext == "rs"))
        .map(|path| {
            let text = std::fs::read_to_string(root.join(&path))
                .with_context(|| format!("could not read {}", path.display()))?;
            Ok((path, text))
        })
        .collect()
}
