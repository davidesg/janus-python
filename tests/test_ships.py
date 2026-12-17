"""What ships: no personal folder, and a server that lists its tools."""
import os

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHIPS = ("src", "tests", "docs", "README.md", "CHANGELOG.md")
#: written split, so that this file does not find itself
PATTERNS = ("/" + "home/", "/" + "Users/", "C:" + "\\\\Users")


def _files():
    for top in SHIPS:
        p = os.path.join(ROOT, top)
        if os.path.isfile(p):
            yield p
        for d, _, fs in os.walk(p):
            if "__pycache__" in d:
                continue
            for f in fs:
                yield os.path.join(d, f)


def test_nothing_that_ships_names_a_personal_folder():
    if not os.path.isdir(os.path.join(ROOT, "src", "janus_tseries")):
        pytest.skip("not a source tree (the suite runs against an installed janus)")
    hits = []
    for f in _files():
        try:
            text = open(f, encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        for n, line in enumerate(text.splitlines(), 1):
            if any(pat in line for pat in PATTERNS):
                hits.append(f"{os.path.relpath(f, ROOT)}:{n}: {line.strip()[:100]}")
    assert not hits, "personal paths in what ships:\n" + "\n".join(hits)


def test_the_server_lists_every_tool():
    pytest.importorskip("mcp")
    import asyncio

    from janus_tseries import mcp_server
    names = {t.name for t in asyncio.run(mcp_server.mcp.list_tools())}
    assert names == {t.__name__ for t in mcp_server.TOOLS}
    assert len(names) == 17


def test_tools_md_is_the_docstrings():
    """docs/TOOLS.md is generated; a docstring changed without regenerating
    it leaves the page saying what the model no longer reads."""
    pytest.importorskip("mcp")
    page = os.path.join(ROOT, "docs", "TOOLS.md")
    gen = os.path.join(ROOT, "tools", "gen_tools_md.py")
    if not (os.path.isfile(page) and os.path.isfile(gen)):
        pytest.skip("not a source tree")
    import importlib.util
    spec = importlib.util.spec_from_file_location("gen_tools_md", gen)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    want = mod.render("janus_tseries.mcp_server", "janus")
    have = open(page, encoding="utf-8").read()
    # the indentation of a description depends on the version of `mcp`
    # (some dedent the docstring, some do not): the text is what counts
    def text(t):
        return [l.strip() for l in t.strip().splitlines()]
    assert text(have) == text(want), \
        "run: python3 tools/gen_tools_md.py janus_tseries.mcp_server janus docs/TOOLS.md"


def test_the_command_says_its_version(capsys, monkeypatch):
    import janus_tseries
    from janus_tseries import mcp_server
    monkeypatch.setattr("sys.argv", ["janus", "--version"])
    mcp_server.main()
    assert capsys.readouterr().out.strip() == "janus-tseries " + janus_tseries.__version__


def test_one_version_in_the_package_and_in_its_metadata():
    import janus_tseries
    toml = os.path.join(ROOT, "pyproject.toml")
    if not os.path.isfile(toml):
        pytest.skip("not a source tree")
    line = next(l for l in open(toml, encoding="utf-8") if l.startswith("version"))
    assert line.split('"')[1] == janus_tseries.__version__
