# 0003: Gates sized for one person

**Status:** accepted

## Problem

Trust should come from checks and not from the model. A large team's full set of checks would cost a solo project more time than it saves.

## Options

| Option | For | Against |
| --- | --- | --- |
| Instructions only | No setup | The agent can forget them |
| A large set of guards, reviewers and test tiers | Thorough | Slow, and mostly guards code that does not exist |
| A few gates that grow after real mistakes | Cheap, and every rule has a reason | Some mistakes get through once |

## Decision

Start with five guards, three reviewers, four task skills and mutation testing on changed code. Every guard has a planted violation that proves it fires.

Left out for now: a coverage target, because mutation testing answers the better question; fuzzing and seeded simulation, until there is a parser or a journal to test; and a nightly run, until the suite is slow.

## Cost

Some classes of mistake are found late. Each one then becomes a guard or a line in a reviewer.
