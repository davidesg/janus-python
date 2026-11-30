"""The readers on what the C engines really write, scored against the tables
the engines themselves print for those runs (tests/data/engines/README.md)."""
import os

import pytest

from janus_tseries import compare, read_evaluation
from janus_tseries.compare import NotComparable

D = os.path.join(os.path.dirname(__file__), "data", "engines")


def ev(name, series=""):
    return read_evaluation(os.path.join(D, name), series)


def test_drvarma_origins_are_numbered_from_its_window():
    e = ev("drvarma_IPC3_diag.recursive")
    assert e.source == "drvarma" and e.series == ["IPC_ES", "IPC_FR", "IPC_DE"]
    assert len(e.rows) == 3 * 48 * 24
    r = e.of("IPC_ES")
    assert (r[0].origin, r[0].label) == (216, "12/2019")
    assert (r[-1].origin, r[-1].label) == (263, "11/2023")
    assert all(x.actual is None for x in r)


def test_drvarma_with_the_data_gives_drvarmas_own_table():
    """RMSE of IPC_ES in the .out of that run: h, n, RMSE."""
    own = {1: (47, 0.864844), 2: (46, 1.450328), 6: (42, 2.286183),
           12: (36, 4.205962), 24: (24, 8.199150)}
    y = [float(l) for l in open(os.path.join(D, "IPC_ES.txt"))]
    assert len(y) == 263
    e = ev("drvarma_IPC3_diag.recursive").with_actuals("IPC_ES", y)
    c = compare(e, e, "IPC_ES")
    for H in c.horizons:
        if H.h in own:
            assert H.n == own[H.h][0]
            assert H.rmse_a == pytest.approx(own[H.h][1], abs=2e-6)
    assert c.dropped_a == 24 * 25 // 2      # forecasts beyond the last datum


def test_drvarma_borrows_the_outcomes_of_drtran():
    """The diagonal system and drtran -0 are the same univariate model: over
    the origins both have, the same forecasts and so the same errors."""
    a = ev("drtran_IPC_ES_uni.csv", "IPC_ES")
    b = ev("drvarma_IPC3_diag.recursive")
    assert a.source == "drtran" and a.rows[0].origin == 216
    c = compare(a, b, "IPC_ES")
    assert c.origins == 24 and len(c.horizons) == 24
    assert all(H.n == 24 for H in c.horizons)
    for H in c.horizons:
        assert H.ratio == pytest.approx(1.0, abs=1e-5)
    assert c.dropped_a == 0 and c.dropped_b == 48 * 24 - 24 * 24
    # the two files differ in the sixth decimal: that is not a difference
    assert all(H.dm is None for H in c.horizons) and c.verdict() == "no gain"


def test_drvec_gives_drvecs_own_table():
    own = {("muskrat", 1): 0.354139, ("mink", 1): 0.344890,
           ("muskrat", 3): 0.707520, ("mink", 3): 0.581797}
    e = ev("drvec_mm_q1.recursive")
    assert e.source == "drvec" and e.series == ["muskrat", "mink"]
    for (s, h), rmse in own.items():
        c = compare(e, e, s)
        assert c.origins == 13
        assert c.horizons[h - 1].rmse_a == pytest.approx(rmse, abs=5e-7)


def test_drvec_against_its_univariate_yardstick():
    a, b = ev("drvec_mm_diag.recursive"), ev("drvec_mm_q1.recursive")
    c = compare(a, b, "mink", labels=("univariate", "VEC"))
    assert c.horizons[0].rmse_a == pytest.approx(0.278563, abs=5e-7)
    assert c.horizons[0].rmse_b == pytest.approx(0.344890, abs=5e-7)
    assert c.horizons[0].ratio > 1.0
    assert c.verdict() in ("no gain", "worsens")
    t = c.table()
    assert "VEC against univariate" in t and "n_eff" in t


def test_two_series_are_not_the_same_data():
    e = ev("drvec_mm_q1.recursive")
    with pytest.raises(NotComparable):
        compare(e, e, "mink", "muskrat")
