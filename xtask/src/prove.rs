//! Plants a violation of each guard in a copy of the repository.
//!
//! A guard passes the proof when it accepts the clean copy and rejects the plant.

use std::{fs, io::Write, path::Path, process::ExitCode};

use anyhow::{Context, Result, bail};
use tempfile::TempDir;

use crate::{guards, repo};

/// Where the proof's own crate goes in the copy.
const SAMPLE: &str = "crates/planted-core";

/// Each guard, and what gets planted for it. A guard may have several.
const PLANTS: &[(&str, &str)] = &[
    ("layers", "zbus"),
    ("live-desktop", "systemctl"),
    ("live-desktop", "pactl"),
    ("module-size", "a long file"),
    ("held-by", "a rule nobody enforces"),
    ("test-ratchet", "a missing test"),
];

pub fn run(root: &Path) -> Result<ExitCode> {
    for guard in guards::ALL {
        let plants = PLANTS.iter().filter(|(name, _)| *name == guard.name);
        if plants.clone().count() == 0 {
            bail!("no planted violation for {}; add one here", guard.name);
        }
        for (_, violation) in plants {
            let copy = copy_of(root)?;
            let clean = (guard.check)(copy.path(), Some("HEAD"))?;
            if !clean.is_empty() {
                bail!("{} rejects the clean repository: {clean:?}", guard.name);
            }
            plant(guard.name, violation, copy.path())?;
            if (guard.check)(copy.path(), Some("HEAD"))?.is_empty() {
                bail!("{} did not notice {violation}", guard.name);
            }
            println!("{}: fires on {violation}", guard.name);
        }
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
    add_sample_crate(copy.path())?;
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

/// Adds a harmless `-core` crate to break, so the proof needs none of the repository's own.
fn add_sample_crate(root: &Path) -> Result<()> {
    let sample = root.join(SAMPLE);
    fs::create_dir_all(sample.join("src"))?;
    fs::write(
        sample.join("Cargo.toml"),
        "[package]\nname = \"planted-core\"\nversion = \"0.0.0\"\nedition = \"2024\"\n",
    )?;
    fs::write(sample.join("src/lib.rs"), "")?;

    let manifest = root.join("Cargo.toml");
    let text = fs::read_to_string(&manifest)?;
    let members = "members = [";
    if !text.contains(members) {
        bail!("Cargo.toml has no `{members}` line to add the sample crate to");
    }
    let listed = text.replacen(members, &format!("{members}\"{SAMPLE}\", "), 1);
    Ok(fs::write(manifest, listed)?)
}

fn plant(guard: &str, violation: &str, root: &Path) -> Result<()> {
    let sample = root.join(SAMPLE);
    let planted = sample.join("src/planted.rs");
    match guard {
        "layers" => append(
            &sample.join("Cargo.toml"),
            "\n[dependencies.zbus]\nversion = \"5\"\n",
        ),
        "live-desktop" => Ok(fs::write(
            planted,
            format!("fn f() {{ Command::new(\"{violation}\"); }}\n"),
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
