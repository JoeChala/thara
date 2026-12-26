# 0006: Rosily keeps its own repository

**Status:** accepted. Replaces the part of 0004 that placed Rosily here

## Problem

Decision 0004 planned to build Rosily in this repository. The owner wants it kept separate.

## Options

| Option | For | Against |
| --- | --- | --- |
| Build it here | Shared code changes in one pull request | Not what the owner wants |
| Separate, and this repository may depend on it | Free to share in both directions | This repository might not build from a public clone |
| Separate, and it may depend on this repository | This repository always builds alone | Shared code has to live here |

## Decision

Rosily lives in its own repository and may use crates from this one, never the reverse.

## Cost

If Crumb or Season needs the naming-pattern, tag or shelf code, that code must live here, and changing it may take two pull requests.
