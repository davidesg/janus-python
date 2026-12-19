"""BUG-0001: the children get a stdin, and what the tools load is loaded
before janus reads stdin. On the package that is imported (the wheel too):
the repro, bugs/BUG-0001-repro/repro.py, checks the same on src/."""
import ast
import json
import os
import pathlib
import subprocess
import sys

import pytest

import janus_tseries


def test_every_child_gets_a_stdin():
    sin = []
    for p in sorted(pathlib.Path(janus_tseries.__file__).parent.rglob("*.py")):
        for n in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
            if (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                    and isinstance(n.func.value, ast.Name) and n.func.value.id == "subprocess"
                    and n.func.attr in ("run", "Popen", "call", "check_call", "check_output")
                    and not {k.arg for k in n.keywords} & {"stdin", "input"}):
                sin.append(f"{p.name}:{n.lineno}")
    assert not sin, sin


PROBE = """
import json, sys
sys.argv = ["janus"]
from mcp.server.fastmcp import FastMCP
def run(self, *a, **k):
    print(json.dumps([m for m in ("fue.page", "pyfug.graphics.eqpage") if m not in sys.modules]))
FastMCP.run = run
from janus_tseries.mcp_server import main
main()
"""


def test_what_the_sheets_load_is_loaded_when_stdin_is_read():
    pytest.importorskip("mcp")
    pytest.importorskip("fue.page")
    pytest.importorskip("pyfug.graphics.eqpage")
    env = dict(os.environ, PYTHONPATH=os.pathsep.join(p for p in sys.path if p))
    r = subprocess.run([sys.executable, "-c", PROBE], capture_output=True, text=True,
                       stdin=subprocess.DEVNULL, timeout=300, env=env)
    assert r.returncode == 0, r.stderr[-2000:]
    assert json.loads(r.stdout.strip().splitlines()[-1]) == []
