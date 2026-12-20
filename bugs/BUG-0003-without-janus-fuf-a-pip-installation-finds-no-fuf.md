---
id: BUG-0003
title: Without $JANUS_FUF, janus finds no fuf in a pip installation, which has fuf-py
status: fixed
severity: medium
component: cycle
found_in: 0.2.1
fixed_in: unreleased (after 0.2.1)
reported: 2026-12-19
reporter: the use test of atsw (art-python docs/ESTUDIO-prueba-de-uso.md §7, finding 5)
tags:
  - fuf
  - install
references:
  - src/janus_tseries/cycle.py find_fuf
  - tests/test_cycle.py needs_fuf (6 tests skipped in the preflight)
---

## Summary

`evaluate_univariate`, `run_cycle` and `janus-cycle` look for a program
`fuf` in the PATH, or in `$JANUS_FUF`. `pip install atsw` installs the port,
`fuf-py`, which serves (its banner is "FUF 1.13"), but only when it is given
explicitly. Without it they answer "NOT RUN: fuf not found".

## Impact

The rolling-origin evaluation of a univariate model and the cycle of a
service do not run in a plain installation of the suite unless the analyst
knows to set `JANUS_FUF`. For the same reason the cycle tests of janus's
suite skip in the preflight (6 tests).

## Reproduction

    python3 bugs/BUG-0003-repro/repro.py   # exits 1 while open

With a PATH that holds `fuf-py` and no `fuf`, and no `$JANUS_FUF`.

## Root cause

`find_fuf` tried only the name `fuf`.

## Fix

With nothing given and no `$JANUS_FUF`, `find_fuf` takes the first of `fuf`
(the C) and `fuf-py` (the port) that is fuf 1.10 or later, in the PATH or
else beside this Python's scripts (the environment's, and the user's of
`pip install --user`): an MCP client may start the server by its full path
without the environment's folder in the PATH. A `fuf` older than 1.10 in the
PATH no longer hides a `fuf-py` that serves.

## Validation

The repro exits 0; `tests/test_bug0002_0003_use.py`.
