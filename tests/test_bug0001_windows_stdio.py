"""BUG-0001: the children get a stdin, and what the tools load is loaded
before janus reads stdin."""
import os
import subprocess
import sys

import pytest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def test_children_and_dlls_do_not_wait_on_the_servers_stdin():
    pytest.importorskip("mcp")
    r = subprocess.run([sys.executable, os.path.join(ROOT, "bugs", "BUG-0001-repro", "repro.py")],
                       capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=600)
    assert r.returncode == 0, r.stdout + r.stderr
