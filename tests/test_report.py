"""The FORECAST REPORT read from the .out of the three C engines."""
import os

import pytest

from janus_tseries import read_reports

D = os.path.join(os.path.dirname(__file__), "data", "engines")


def reports(name):
    return {r.series: r for r in read_reports(os.path.join(D, name))}


def test_drvarma():
    r = reports("drvarma_IPC_ES_FR_O240.out")
    assert list(r) == ["IPC_ES", "IPC_FR"]
    es = r["IPC_ES"]
    assert (es.origin, es.lead) == ("12/2021", 6)
    assert len(es.observed) == 7 and len(es.forecasts) == 6
    last = es.observed[-1]
    assert (last.date, last.level, last.err) == ("12/2021", 103.9650, 1.1065)
    assert last.level_sd is None and last.annual == 6.3443
    f = es.forecasts[0]
    assert (f.date, f.level, f.level_sd, f.err) == ("1/2022", 103.4099, 0.2503, None)
    assert (f.period, f.period_sd, f.annual, f.annual_sd) == (-0.5354, 0.2503, 5.7997, 0.2503)


def test_drtran_writes_the_same_table_as_drvarma():
    """drtran -0 and the diagonal system are the same two univariate models,
    with the same window and the same origin."""
    a, b = reports("drtran_IPC_ES_FR_O240.out"), reports("drvarma_IPC_ES_FR_O240.out")
    assert set(a) == set(b)
    for s in a:
        assert a[s].origin == b[s].origin and len(a[s].lines) == len(b[s].lines)
        for x, y in zip(a[s].lines, b[s].lines):
            assert x.date == y.date
            for u, v in zip((x.level, x.level_sd, x.period, x.period_sd,
                             x.annual, x.annual_sd, x.err),
                            (y.level, y.level_sd, y.period, y.period_sd,
                             y.annual, y.annual_sd, y.err)):
                assert (u is None) == (v is None)
                if u is not None:
                    assert u == pytest.approx(v, abs=1.01e-4)


def test_drvec_annual_data_have_no_annual_variation():
    r = reports("drvec_mm_q1_O50.out")
    assert list(r) == ["muskrat", "mink"]
    m = r["muskrat"]
    assert (m.origin, m.lead) == ("1899", 4)
    assert len(m.observed) == 5 and len(m.forecasts) == 4
    assert all(l.annual is None and l.annual_sd is None for l in m.lines)
    assert m.observed[-1].err == 0.3632 and m.forecasts[0].level_sd == 0.2070


def test_a_file_without_the_table_is_refused(tmp_path):
    p = tmp_path / "x.out"
    p.write_text("nothing here\n")
    with pytest.raises(ValueError):
        read_reports(str(p))
