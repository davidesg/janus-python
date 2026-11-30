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
