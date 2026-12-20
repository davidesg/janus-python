"""BUG-0002: the server announces janus's version. BUG-0003: without
$JANUS_FUF, find_fuf takes fuf-py when there is no fuf that serves. On the
package that is imported (the wheel too)."""
import asyncio
import os
import stat
import sys

import pytest

from janus_tseries import cycle


def test_bug0002_initialize_announces_januss_version():
    pytest.importorskip("mcp")
    import janus_tseries
    from janus_tseries import mcp_server
    from mcp.shared.memory import create_connected_server_and_client_session

    async def run():
        async with create_connected_server_and_client_session(
                mcp_server.mcp._mcp_server) as s:
            return await s.initialize()

    assert asyncio.run(run()).serverInfo.version == janus_tseries.__version__


def _fake(d, name, banner):
    """A program that prints fuf's banner, as fuf does when run alone."""
    if os.name == "nt":
        p = d / (name + ".bat")
        p.write_text(f"@echo {banner}\n")
    else:
        p = d / name
        p.write_text(f"#!/bin/sh\necho '{banner}'\n")
        p.chmod(p.stat().st_mode | stat.S_IXUSR)
    return str(p)


@pytest.fixture
def only_path(monkeypatch, tmp_path):
    monkeypatch.delenv("JANUS_FUF", raising=False)
    monkeypatch.setenv("PATH", str(tmp_path))
    monkeypatch.setattr(cycle, "_which", lambda n: cycle.shutil.which(n))
    return tmp_path


def test_bug0003_fuf_py_when_there_is_no_fuf(only_path):
    py = _fake(only_path, "fuf-py", "FUF 1.13 (Python port)")
    assert os.path.samefile(cycle.find_fuf(), py)


def test_bug0003_an_old_fuf_does_not_hide_fuf_py(only_path):
    _fake(only_path, "fuf", "FUF 1.09: old")
    py = _fake(only_path, "fuf-py", "FUF 1.13 (Python port)")
    assert os.path.samefile(cycle.find_fuf(), py)


def test_bug0003_the_c_first(only_path):
    c = _fake(only_path, "fuf", "FUF 1.13: the C")
    _fake(only_path, "fuf-py", "FUF 1.13 (Python port)")
    assert os.path.samefile(cycle.find_fuf(), c)


def test_bug0003_none_says_so(only_path):
    with pytest.raises(ValueError, match="neither fuf nor fuf-py"):
        cycle.find_fuf()


def test_bug0003_beside_this_python(monkeypatch, tmp_path):
    """An MCP client may start the server by its full path: the scripts of
    the environment need not be in the PATH."""
    monkeypatch.delenv("JANUS_FUF", raising=False)
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    py = _fake(scripts, "fuf-py", "FUF 1.13 (Python port)")
    import sysconfig
    monkeypatch.setattr(sysconfig, "get_path", lambda *a, **k: str(scripts))
    assert os.path.samefile(cycle.find_fuf(), py)
