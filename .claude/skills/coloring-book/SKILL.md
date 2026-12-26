---
name: coloring-book
description: Turn a finished reference feature on dev into an exercise the owner writes by hand. Use after a feat/ branch is merged into dev.
---

1. Copy `docs/coloring-books/TEMPLATE.md` to `docs/coloring-books/<feature>.md` on `dev`.
2. Give the public types and signatures, never the bodies. Do not describe the reference's private structure.
3. List every acceptance test file on its own `- test:` line, exactly as in the template. Add shared test helpers too.
4. Check that the tests can be passed by a different design. If one cannot, fix the test on `dev` first.
5. Order the steps so a test turns green early.
6. Write hints from a question to an approach. No hint contains the solution.
7. Read it once as someone who has not seen the reference. Anything needed to start must be there.
