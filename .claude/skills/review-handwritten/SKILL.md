---
name: review-handwritten
description: Review the owner's handwritten Rust on a color/ branch and teach from it. Use when the owner asks for a review, is stuck, or has finished a coloring book.
---

Do not edit `crates/` here.

1. Run `just test` and `just lint`. If a test fails, ask what the owner expected before explaining.
2. If the owner is stuck, give one hint at a time. Give code only when asked outright, and then only the smallest piece.
3. Review in this order: wrong results, lost files or a stuck desktop, unclear ownership or errors, then style.
4. For each point, give the line, a concrete case that goes wrong, and the Rust idea behind it.
5. Say what is good and why, when it is.
6. A design that differs from the reference is not a fault. Say which trade-off each one makes.
