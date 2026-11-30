"""janus's comparison is lib/fcomp's (atsw-gui), and gives its numbers.

The two CSV are lib/fcomp/datos: `drtran -C` of the airline model of the
Spanish CPI alone (A, the yardstick) and with the oil price (B). The expected
values are those lib/fcomp/test_fcomp.c holds the C to, with its tolerances.
"""
import os

import pytest

from janus_tseries import compare, diebold_mariano, read_evaluation
from janus_tseries.compare import NotComparable, t_two_sided
from janus_tseries.evaluation import Evaluation, Row

D = os.path.join(os.path.dirname(__file__), "data", "fcomp")
RMSE_A = [0.2185, 0.3389, 0.3855, 0.4397, 0.4817, 0.5111]
RMSE_B = [0.2551, 0.4300, 0.5470, 0.6465, 0.7142, 0.7499]
RATIO = [1.168, 1.269, 1.419, 1.470, 1.483, 1.467]
DM = [-1.41, -2.17, -2.20, -2.29, -2.30, -1.99]
P = [0.1679, 0.0379, 0.0359, 0.0295, 0.0286, 0.0555]


@pytest.fixture(scope="module")
def ab():
    return (read_evaluation(os.path.join(D, "airline_uni.csv"), "CPI"),
            read_evaluation(os.path.join(D, "airline_wti.csv"), "CPI"))


def test_the_numbers_are_fcomps(ab):
    c = compare(*ab)
    assert len(c.horizons) == 6 and c.origins == 31
    for i, H in enumerate(c.horizons):
        assert H.h == i + 1
        assert H.rmse_a == pytest.approx(RMSE_A[i], abs=5e-5)
        assert H.rmse_b == pytest.approx(RMSE_B[i], abs=5e-5)
        assert H.ratio == pytest.approx(RATIO[i], abs=5e-4)
        assert H.dm == pytest.approx(DM[i], abs=5e-3)
        assert H.p == pytest.approx(P[i], abs=5e-5)


def test_to_the_last_figure(ab):
    """Against lib/fcomp itself, at 15 significant figures."""
    ref = [l.split() for l in open(os.path.join(D, "fcomp_full_precision.txt"))]
    c = compare(*ab)
    assert len(ref) == len(c.horizons) == 6
    for H, r in zip(c.horizons, ref):
        assert (H.h, H.n) == (int(r[0]), int(r[1]))
        for mine, theirs in zip((H.rmse_a, H.rmse_b, H.ratio, H.dm, H.p), map(float, r[2:])):
            assert mine == pytest.approx(theirs, rel=1e-11)


def test_ratio_and_dm_say_the_same(ab):
    for H in compare(*ab).horizons:
        assert (H.ratio > 1.0) == (H.dm < 0.0)


def test_the_error_is_observed_minus_forecast_whatever_the_file_says(ab):
    """drtran's CSV carries forecast - actual; janus does not read it."""
    a, _b = ab
    r = a.rows[0]
    assert (r.actual, r.forecast) == (79.896, 79.468382)
    assert r.error == pytest.approx(0.427618, abs=1e-9)      # the file says -0.427618


def test_a_model_against_itself(ab):
    a, _b = ab
    c = compare(a, a)
    assert all(H.ratio == 1.0 and H.dm is None for H in c.horizons)


def test_different_data_are_refused(ab):
    a, b = ab
    moved = Evaluation([Row(r.series, r.origin, r.horizon, r.actual + 1.0, r.forecast)
                        for r in b.rows], "drtran")
    with pytest.raises(NotComparable, match="not the same data"):
        compare(a, moved)


def test_only_the_common_origins_enter(ab):
    a, b = ab
    cut = Evaluation([r for r in b.rows if r.origin != b.rows[0].origin], "drtran")
    c = compare(a, cut)
    assert c.origins == 30 and c.dropped_a == 6 and c.dropped_b == 0


def test_the_t_tail():
    assert t_two_sided(0.0, 10) == pytest.approx(1.0)
    assert t_two_sided(2.228138852, 10) == pytest.approx(0.05, abs=1e-8)
    assert t_two_sided(-12.706204736, 1) == pytest.approx(0.05, abs=1e-8)


def test_dm_needs_two_pairs():
    assert diebold_mariano([1.0], [2.0], 1) is None
