# 0009: Season is now called Scene

**Status:** accepted

## Problem

Season switches the desktop between modes such as theater and casual. Seasons change slowly, in a fixed order, and nobody chooses them. `season switch theater` does not explain itself.

## Options

| Option | For | Against |
| --- | --- | --- |
| Keep `season` | No work | The name does not fit, and it is taken on crates.io |
| `scene` | Smart lights already use the word for saved settings you switch to. A stage has scenes, and *thara* is a raised platform. Free on crates.io on 2026-12-27 | A common word, so harder to search for |
| `arangu`, Malayalam for a stage | Matches Thara | Few people would guess what it does |

## Decision

The tool, its crates, its repository and its state folder are called `scene`. We changed it now because no user has saved state yet.

## Cost

Decisions 0004, 0006 and 0007 and the plan for splitting the repositories still say Season. They record what was decided at the time.
