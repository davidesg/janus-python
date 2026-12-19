---
id: BUG-0001
title: On Windows the tools that run fuf say "not the program fuf", and the sheets of a case can hang, because children and DLLs wait on the server's stdin
status: fixed
severity: high
component: server
found_in: 0.2.0
fixed_in: unreleased (after 0.2.0)
reported: 2026-12-19
reporter: David / Claude — the use test of atsw 2.2.0 (art-python atsw-suite/preflight/uso.py)
tags:
  - windows
  - mcp
  - stdio
references:
  - src/janus_tseries/cycle.py fuf_version (:254), run of fuf (:285)
  - src/janus_tseries/case.py the sheets (:288, :302, :393, :420)
  - src/janus_tseries/mcp_server.py main, _preload
  - drtran-python docs/BUGS.md BUG-91; sima-python bugs/BUG-0022 (the same cause)
  - bugs/BUG-0001-repro/repro.py
---

## Summary

janus runs fuf (and fue, pdftocairo) with `subprocess.run` without a `stdin`,
so the child inherits the server's: the client's pipe. On Windows, while the
server reads stdin from that pipe in another thread, the child waits on it at
its start. `fuf_version` gives up at 30 s and the tool answers
"NOT RUN: ...fuf-py.EXE: not the program fuf". The sheets of a case import
`fue.page` and `pyfug` when called, which load DLLs (fue's engine, scipy,
matplotlib): the same wait. Linux and macOS are not affected.

## Impact

On Windows, with an MCP client, `evaluate_univariate` and `run_cycle` do not
run, and with them `compare_forecasts` and `service_bulletin` have nothing to
read; `model_sheets` with no fue C at hand can hang. Every version so far.

## Reproduction

The use test of atsw 2.2.0 from PyPI on windows-latest, Python 3.10
(2026-12-19): `janus.evaluate_univariate` and `janus.run_cycle` 30.0 s each,
"NOT RUN: D:\...\venv\Scripts\fuf-py.EXE: not the program fuf"; `fuf-py`
from the command line, 1 s.

The wait shows only on Windows; what prevents it is checked everywhere.
`python3 bugs/BUG-0001-repro/repro.py` (exits 1 while open):

```
before  subprocess calls with the server's stdin: case.py:393, case.py:420, cycle.py:285, cycle.py:254
        not loaded when the server starts reading stdin: fue.page, pyfug.graphics.eqpage
after   subprocess calls with the server's stdin: none
        not loaded when the server starts reading stdin: none
```

## Root cause

Children that inherit the stdin of a stdio server, and lazy imports of modules
that load a DLL.

## Fix

`stdin=subprocess.DEVNULL` in the four calls. `mcp_server._preload()`, called
in `main()` before the server runs: it imports fue (and loads its engine),
`fue.page`, `pyfug.graphics.eqpage` and matplotlib with Agg, when installed.

## Validation

`tests/test_bug0001_windows_stdio.py` runs the repro. On Windows, the use test
of the suite (`uso.py`) with this branch.
