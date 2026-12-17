"""The registry of a service and the bulletin of its origin."""
import os

import pytest

from janus_tseries import read_service

D = os.path.join(os.path.dirname(__file__), "data", "service")


def test_the_registry_is_read_with_its_reports():
    s = read_service(os.path.join(D, "prices.toml"))
    assert s.name == "A service of two chapters"
    assert [c.title for c in s.chapters] == ["Prices", "Furs"]
    es, fr = s.chapters[0].entries
    assert (es.series, es.name, es.unit, es.source) == (
        "IPC_ES", "CPI, Spain", "2021 = 100", "INE")
    assert (fr.name, fr.report.origin) == ("IPC_FR", "12/2021")
    assert s.chapters[1].entries[0].series == "MINK"     # the only one in its .out
    assert s.origins() == ["12/2021", "1911"]


def test_signals_and_bulletin():
    s = read_service(os.path.join(D, "prices.toml"))
    (ch, name, z), = s.signals()
    assert (ch, name) == ("Prices", "CPI, Spain") and z == pytest.approx(4.42, abs=0.01)
    assert s.signals(band=5.0) == []
    b = s.bulletin().splitlines()
    assert b[0] == "A service of two chapters"
    assert b[2].startswith("Forecast origin: 12/2021, 1911  (the series do NOT")
    assert b[4] == "SIGNALS: 1 last datum beyond 2 SD"
    assert b[5] == "  Prices: CPI, Spain (+4.4 SD)"
    for head in ("TRACKING: Prices", "SUMMARY: Prices", "TRACKING: Furs", "SUMMARY: Furs",
                 "CPI, Spain  2021 = 100 · INE", "IPC_FR      - · INSEE"):
        assert head in b


def _write(tmp_path, text):
    p = tmp_path / "s.toml"
    p.write_text(text)
    return str(p)


OUT = os.path.join(os.path.dirname(__file__), "data", "engines",
                   "drvarma_IPC_ES_FR_O240.out")


@pytest.mark.parametrize("text, says", [
    ("name = 'x'\n", "no chapter"),
    ("[[chapter]]\ntitle = 'P'\n", "has no series"),
    ("[[chapter]]\ntitle = 'P'\n[[chapter.series]]\ntitle = 'a'\n", "without its `out`"),
    (f"[[chapter]]\ntitle = 'P'\n[[chapter.series]]\nout = '{OUT}'\n", "say which"),
    (f"[[chapter]]\ntitle = 'P'\n[[chapter.series]]\nout = '{OUT}'\nseries = 'Z'\n",
     "no FORECAST REPORT of 'Z'"),
    (f"[[chapter]]\ntitle = 'P'\n[[chapter.series]]\nout = '{OUT}'\nunits = 'a'\n",
     "is not a key"),
    ("name = \n", "not a registry"),
])
def test_what_a_registry_cannot_be(tmp_path, text, says):
    with pytest.raises(ValueError, match=says):
        read_service(_write(tmp_path, text))


def test_the_bulletin_as_a_page(tmp_path):
    s = read_service(os.path.join(D, "prices.toml"))
    h = s.html()
    assert h.startswith("<!DOCTYPE html>") and "<script" not in h
    assert "http" not in h                                  # nothing fetched
    assert "<h1>A service of two chapters</h1>" in h
    assert "Signals: 1 last datum beyond 2 SD" in h
    assert '<a href="#s0-IPC_ES">CPI, Spain</a> (+4.4 SD)' in h
    assert h.count("<tr class=signal>") == 1                # the row of the signal
    assert h.index("Signals:") < h.index("<h2>Prices</h2>") < h.index("<h2>Furs</h2>")
    # every figure of the text bulletin's tables is on the page
    rows = [l for l in s.bulletin().splitlines() if l.startswith("CPI, Spain ")]
    assert len(rows) == 3                       # tracking, summary, declaration
    for x in rows[0].split()[3:6] + rows[1].split()[3:5]:
        assert x.strip("()") in h
    # each series opens onto its report, as the engine wrote it
    assert '<details id="s0-IPC_FR">' in h and "VARIABLE NAME: IPC_FR" in h
    assert 'class="fc"' in h and 'href="keys.html"' in h
    index, keys = s.write_html(str(tmp_path / "site"))
    assert os.path.basename(index) == "index.html"
    assert open(index, encoding="utf-8").read() == s.html(folder=str(tmp_path / "site"))
    k = open(keys, encoding="utf-8").read()
    for word in ("ERR", "P+", "Shading", "Signal"):
        assert word in k
    assert "<a " not in k                   # one page of keys for every bulletin


def test_the_page_links_to_the_page_of_the_engine(tmp_path):
    out = os.path.join(os.path.dirname(__file__), "data", "fuf", "MINK_m01_anual.out")
    p = _write(tmp_path, "name = 'a < b'\n[[chapter]]\ntitle = 'P & Q'\n"
               f"[[chapter.series]]\nout = '{out}'\npage = 'pages/MINK.png'\n"
               f"[[chapter.series]]\nout = '{out}'\ntitle = 'again'\n"
               "page = 'https://example.org/MINK.html'\n")
    s = read_service(p)
    h = s.html(folder=str(tmp_path / "site"))
    assert "<h1>a &lt; b</h1>" in h and "<h2>P &amp; Q</h2>" in h     # escaped
    assert 'href="../pages/MINK.png"' in h                 # relative to the folder
    assert 'href="pages/MINK.png"' in s.html()             # ... or to the registry
    assert 'href="https://example.org/MINK.html"' in h
