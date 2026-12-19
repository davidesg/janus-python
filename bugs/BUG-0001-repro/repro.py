"""BUG-0001: on Windows janus's tools that run fuf (evaluate_univariate,
run_cycle) fail with "not the program fuf", and the sheets of a case
(model_sheets) can hang. The child processes inherited the server's stdin, the
client's pipe, and the tools import fue and pyfug (DLLs) when they are called;
on Windows, while the server reads stdin from that pipe, both wait (the use
test of atsw 2.2.0 on windows-latest, 2026-12-19; drtran BUG-91, sima BUG-0022).

The hang shows only on Windows. What prevents it is checked everywhere:
  1. every subprocess call in the package gives its child a stdin;
  2. when the server starts reading stdin, what the tools load is loaded
     (janus's main() with FastMCP.run replaced by a check of sys.modules).

    python3 bugs/BUG-0001-repro/repro.py      Exits 1 while open.
"""
import ast
import json
import os
import pathlib
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "..", "src")

sin_stdin = []
for p in sorted(pathlib.Path(SRC, "janus_tseries").rglob("*.py")):
    for n in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
        if (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                and isinstance(n.func.value, ast.Name) and n.func.value.id == "subprocess"
                and n.func.attr in ("run", "Popen", "call", "check_call", "check_output")
                and not {k.arg for k in n.keywords} & {"stdin", "input"}):
            sin_stdin.append(f"{p.name}:{n.lineno}")
print("subprocess calls with the server's stdin:", ", ".join(sin_stdin) or "none")

NEEDED = ["fue.page", "pyfug.graphics.eqpage"]
PROBE = f"""
import json, sys
sys.path.insert(0, {SRC!r})
sys.argv = ["janus"]
from mcp.server.fastmcp import FastMCP
def run(self, *a, **k):
    print(json.dumps([m for m in {NEEDED!r} if m not in sys.modules]))
FastMCP.run = run
from janus_tseries.mcp_server import main
main()
"""
missing = []
try:
    import fue.page, pyfug.graphics.eqpage  # noqa: E401,F401 -- janus-tseries[sheets]
except ImportError:
    print("without janus-tseries[sheets]: the second check does not apply")
else:
    r = subprocess.run([sys.executable, "-c", PROBE], capture_output=True, text=True,
                       stdin=subprocess.DEVNULL, timeout=300)
    if r.returncode != 0:
        print(r.stderr[-2000:])
        sys.exit(2)
    missing = json.loads(r.stdout.strip().splitlines()[-1])
    print("not loaded when the server starts reading stdin:", ", ".join(missing) or "none")
sys.exit(1 if sin_stdin or missing else 0)
