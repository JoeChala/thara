# Thara

Small Rust tools that sit on top of Ubuntu. *Thara* (തറ) is Malayalam for a floor or raised platform: the base the tools stand on. The first one is [`scene`](https://github.com/JoeChala/scene), which will switch the desktop between modes such as developer, theater, casual and model training.

**Status:** repository setup only. No feature is built yet.

## Start

You need [rustup](https://rustup.rs), git and Python 3. The first time, before anything else:

```bash
git init -b main
git add -A
git commit -m "chore: set up the repository"
git branch dev
```

Then, on every machine:

```bash
export PATH="$HOME/.cargo/bin:$PATH"
./scripts/setup.sh
just check
```

## Everyday commands

| Command | What it does |
| --- | --- |
| `just check-fast` | Format check, lint, guards and tests |
| `just check` | The full gate, the same one CI runs |
| `just test undo` | Only the tests whose name contains `undo` |
| `just mutants` | Breaks the changed code on purpose to see whether a test notices |

## How it is written

Claude is used as a development tool here. Every change passes the same checks, whoever wrote it.

[CONTRIBUTING.md](CONTRIBUTING.md) has the full workflow, [the shared rules](docs/shared/architecture.md) say how every tool behaves, and [ARCHITECTURE.md](ARCHITECTURE.md) says what this repository holds.
