# 0004: Tools with their own users keep their own repository

**Status:** replaced by 0006 for Rosily, and by 0007 for the rest

## Problem

Some tools, such as Rice and Burrow, are useful alone. Others share code and change together.

## Options

| Option | For | Against |
| --- | --- | --- |
| Everything in one repository | One change, one pull request | Rice and Burrow lose their own releases and history |
| One repository for each tool | Independent releases | Changing shared code needs a pull request in each |
| A parent for coupled tools, with separate repositories beside it | Each tool lives where it changes least painfully | Two places to look |

## Decision

Season, Cellar, Rosily, Kiln and Crumb live here. Rice, Burrow and Cairn keep their own repositories. They can be cloned into `external/`, which git ignores. There are no submodules.

Dependencies go one way: this repository may use Rice, and Rice never uses this one. Burrow has no dependency in either direction, so a bug elsewhere cannot reach it.

## Cost

A change that spans Rice and this repository needs two pull requests. Reconsider if that becomes common.
