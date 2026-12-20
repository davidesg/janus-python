---
id: BUG-0002
title: janus's MCP server announces the version of the mcp library, not its own
status: fixed
severity: low
component: server
found_in: 0.2.1
fixed_in: unreleased (after 0.2.1)
reported: 2026-12-19
reporter: the use test of atsw (art-python docs/ESTUDIO-prueba-de-uso.md §3, finding 1)
tags:
  - mcp
  - version
references:
  - src/janus_tseries/mcp_server.py build_server
  - mcp/server/lowlevel/server.py (create_initialization_options)
  - art-python BUG-0276, drtran-python BUG-92, sima-python BUG-0023 (the same)
---

## Summary

In the protocol's `initialize`, `serverInfo.version` is the version of the
`mcp` package (1.30.0), not janus-tseries's. A client that shows it says
"janus 1.30.0".

## Impact

Nothing breaks. It misleads whoever checks which janus is connected. The
four servers of the suite had it.

## Reproduction

    python3 bugs/BUG-0002-repro/repro.py   # exits 1 while open

## Root cause

`FastMCP(...)` takes no server version and builds its low-level server
without one; `create_initialization_options` then falls back on the version
of `mcp`.

## Fix

The server is given `janus_tseries.__version__` when it is built.

## Validation

The repro exits 0; `tests/test_bug0002_0003_use.py` checks it through the
`initialize` of an in-memory session.
