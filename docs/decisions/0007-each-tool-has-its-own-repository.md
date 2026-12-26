# 0007: Each tool has its own repository, and Thara holds what they share

**Status:** accepted. Replaces the single workspace in 0002 and the rest of 0004

## Problem

Season, Cellar, Kiln and Crumb are different tools with different users. Rice, Rosily, Cairn and Burrow already live alone. Keeping four more tools in one repository gives them a shared README, issue list and history that fit none of them.

Written rules do not enforce themselves, so moving the tools out must not leave the checks behind.

## Options

| Option | For | Against |
| --- | --- | --- |
| Keep the tools here | One set of checks. Shared code changes in one pull request | No tool has its own identity |
| Separate tools, Thara holds documents only | Simple | Nothing enforces the rules |
| Separate tools, checks copied by hand | No machinery | The copies drift apart unnoticed |
| Separate tools, checks shipped as an installed program | One thing to install | Versions can differ, file permissions can be lost, and Thara ends up checking itself against its own copy |
| Separate tools, with committed copies that git compares with Thara | Small, works offline, and git already notices every kind of difference | Each tool carries files it did not write |

## Decision

Each tool has its own repository. Thara holds three things:

1. The shared rules.
2. The master copy of the shared files, including the guards in `xtask`. Each tool commits an exact copy and records which Thara commit it came from. CI compares the two.
3. Shared crates, once a second tool needs the code.

Tools may depend on Thara. Thara never depends on a tool. The split between `-core` crates and `adapters` from 0002 still holds inside each tool. Burrow uses nothing from here.

## Cost

A change to shared code needs a pull request in Thara and then one in each tool. A tool stays on old rules until someone updates its pin. Reconsider if most changes to a tool also need a change here.

Before the first shared crate, two things must change: `deny.toml` refuses crates from git, and the `layers` guard does not look at them.
