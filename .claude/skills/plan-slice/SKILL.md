---
name: plan-slice
description: Plan one feature before any code is written. Use when the owner asks to add, build or change a feature.
---

1. Read `docs/shared/architecture.md`, `ARCHITECTURE.md`, the guidelines and the code this touches.
2. Pick the smallest slice that someone can use. Say what you left out.
3. If an answer would change what gets built, ask the owner. Ask one question at a time.
4. Copy `docs/plans/TEMPLATE.md` to `docs/plans/<feature>.md` and fill every section. Tie each task to a result under "Done when" and to a check.
5. For anything that changes files or the desktop, list each failure and how it rolls back.
6. Have the `architecture-reviewer` and `test-integrity-reviewer` agents read the plan. Fix what they find.
7. Show the owner the plan and stop. Only the owner marks it approved.
