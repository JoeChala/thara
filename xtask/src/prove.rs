//! Plants a violation of each guard in a copy of the repository.
//!
//! A guard passes the proof when it accepts the clean copy and rejects the plant.

use std::{fs, io::Write, path::Path, process::ExitCode};

use anyhow::{Context, Result, bail};
use tempfile::TempDir;

use crate::{guards, repo};

pub fn run(root: &Path) -> Result<ExitCode> {
    for guard in guards::ALL {
        let copy = copy_of(root)?;
        let clean = (guard.check)(copy.path(), Some("HEAD"))?;
        if !clean.is_empty() {
            bail!("{} rejects the clean repository: {clean:?}", guard.name);
        }
        plant(guard.name, copy.path())?;
        if (guard.check)(copy.path(), Some("HEAD"))?.is_empty() {
            bail!("{} did not notice its planted violation", guard.name);
        }
        println!("{}: fires", guard.name);
    }
    Ok(ExitCode::SUCCESS)
}

fn copy_of(root: &Path) -> Result<TempDir> {
    let copy = tempfile::tempdir()?;
    for path in repo::files(root)? {
        let target = copy.path().join(&path);
        fs::create_dir_all(target.parent().context("file without a parent")?)?;
        fs::copy(root.join(&path), target)?;
    }
    let git = |args: &[&str]| repo::output(copy.path(), "git", args);
    git(&["init", "--quiet"])?;
    git(&["add", "--all"])?;
    git(&[
        "-c",
        "user.name=proof",
        "-c",
        "user.email=proof@localhost",
        "-c",
        "commit.gpgsign=false",
        "commit",
        "--quiet",
        "--message=clean copy",
    ])?;
    Ok(copy)
}

fn plant(guard: &str, root: &Path) -> Result<()> {
    let planted = root.join("crates/season-core/src/planted.rs");
    match guard {
        "layers" => append(
            &root.join("crates/season-core/Cargo.toml"),
            "\n[dependencies.zbus]\nversion = \"5\"\n",
        ),
        "live-desktop" => Ok(fs::write(
            planted,
            "fn f() { Command::new(\"systemctl\"); }\n",
        )?),
        "module-size" => Ok(fs::write(planted, "// line\n".repeat(401))?),
        "held-by" => append(
            &root.join("docs/guidelines/rust.md"),
            "\n## A wish\n\nBe careful.\n",
        ),
        "test-ratchet" => {
            let file = root.join("xtask/src/guards.rs");
            let text = fs::read_to_string(&file)?;
            Ok(fs::write(file, text.replacen("    #[test]\n", "", 1))?)
        }
        other => bail!("no planted violation for {other}; add one here"),
    }
}

fn append(path: &Path, text: &str) -> Result<()> {
    let mut file = fs::OpenOptions::new().append(true).open(path)?;
    Ok(file.write_all(text.as_bytes())?)
}
