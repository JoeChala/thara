//! Repository guards, and the proof that each one fires.

mod guards;
mod prove;
mod repo;

use std::{env, path::Path, process::ExitCode};

use anyhow::{Context, Result, bail};

fn main() -> Result<ExitCode> {
    let root = Path::new(env!("CARGO_MANIFEST_DIR"))
        .parent()
        .context("xtask has no parent directory")?;
    match env::args().nth(1).as_deref() {
        Some("guards") => run_guards(root),
        Some("prove-guards") => prove::run(root),
        other => bail!("expected `guards` or `prove-guards`, got {other:?}"),
    }
}

fn run_guards(root: &Path) -> Result<ExitCode> {
    let base = env::var("RATCHET_BASE").ok().filter(|b| !b.is_empty());
    if base.is_none() {
        println!("test-ratchet: not compared, RATCHET_BASE is unset (CI sets it)");
    }
    let mut failed = false;
    for guard in guards::ALL {
        let problems = (guard.check)(root, base.as_deref())
            .with_context(|| format!("guard {} could not run", guard.name))?;
        for problem in &problems {
            eprintln!("{}: {problem}", guard.name);
        }
        failed |= !problems.is_empty();
    }
    if failed {
        return Ok(ExitCode::FAILURE);
    }
    println!("{} guards passed", guards::ALL.len());
    Ok(ExitCode::SUCCESS)
}
