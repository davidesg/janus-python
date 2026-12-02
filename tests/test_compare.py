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


def _ev(errors_by_h):
    """An evaluation whose errors are given: the outcome is 0, the forecast -e."""
    from janus_tseries import Evaluation, Row
    return Evaluation([Row("Y", o, h, 0.0, -e)
                       for h, es in errors_by_h.items() for o, e in enumerate(es, 1)])


def test_a_significant_difference_under_two_per_cent_is_no_difference():
    """B's errors are A's shrunk by 1 %: Diebold-Mariano cannot miss it, and
    the two forecast the same."""
    import random
    from janus_tseries import MATERIAL, compare
    rng = random.Random(7)
    e = [rng.gauss(0.0, 1.0) for _ in range(60)]
    c = compare(_ev({1: e}), _ev({1: [0.99 * x for x in e]}))
    H = c.horizons[0]
    assert H.ratio == pytest.approx(0.99) and H.p < 0.001
    assert MATERIAL == 0.02
    assert H.reading() == "same" and H.reading(material=0.0) == "better"
    assert c.verdict() == "no gain" and c.verdict(material=0.0) == "improves"
    t = c.table()
    assert "at least 2 % apart" in t
    assert "Significant but under 2 % of RMSE, so not a difference: h = 1." in t
    c = compare(_ev({1: e}), _ev({1: [0.9 * x for x in e]}))
    assert c.verdict() == "improves"
    c = compare(_ev({1: [0.9 * x for x in e]}), _ev({1: e}))
    assert c.verdict() == "worsens"


def test_balanced_origins():
    """Origins 1..10 have h = 1, only 1..6 have h = 2: balanced keeps the six."""
    from janus_tseries import compare
    e1, e2 = [float(i) for i in range(1, 11)], [float(i) for i in range(1, 7)]
    a = _ev({1: e1, 2: e2})
    b = _ev({1: [2 * x for x in e1], 2: [2 * x for x in e2]})
    assert [H.n for H in compare(a, b).horizons] == [10, 6]
    c = compare(a, b, balanced=True)
    assert [H.n for H in c.horizons] == [6, 6] and c.origins == 6


def test_several_models_side_by_side():
    import random
    from janus_tseries import compare_several, table_several
    rng = random.Random(3)
    e = [rng.gauss(0.0, 1.0) for _ in range(60)]
    cs = compare_several(_ev({1: e}), {"near": _ev({1: [0.99 * x for x in e]}),
                                       "good": _ev({1: [0.8 * x for x in e]}),
                                       "bad": _ev({1: [1.3 * x for x in e]})},
                         label="base")
    assert [c.verdict() for c in cs] == ["no gain", "improves", "worsens"]
    t = table_several(cs).splitlines()
    assert t[2].split() == ["h", "RMSE", "base", "near", "good", "bad"]
    assert t[3].split()[2:] == ["0.990", "0.800", "+", "1.300", "-"]
    assert t[-3:] == ["near: not told apart: not justified by its forecasts (60 origins).",
                      "good: forecasts better: it is kept (60 origins).",
                      "bad: forecasts worse: it is not kept (60 origins)."]


def _named(name, source, actual=None):
    return Evaluation([Row(name, o, h, actual, 1.0 + 0.1 * o + h)
                       for o in range(10, 20) for h in (1, 2)], source)


def test_another_series_is_not_taken_for_the_one_asked():
    """One series in B under another name is another series, unless B is a
    drtran CSV (which names none) or the analyst names B's."""
    a, b = _named("FR_CPI", "drvarma", 5.0), _named("ES_CPI", "drvarma", 5.0)
    with pytest.raises(NotComparable, match="carries only 'ES_CPI'"):
        compare(a, b, "FR_CPI")
    assert compare(a, b, "FR_CPI", "ES_CPI").origins == 10
    assert compare(a, _named("Y", "drtran", 5.0), "FR_CPI").origins == 10


def test_no_outcomes_at_all_asks_for_the_data():
    a, b = _named("X", "drvarma"), _named("X", "drvarma")
    with pytest.raises(NotComparable, match="give the file of the series"):
        compare(a, b, "X")


def test_no_test_without_enough_independent_forecasts():
    """EA_HICP, 2 Dec 2026: 35 origins, 24 ahead. With h near n the HAC
    variance is zero by identity and DM came out at 1e8 with p = 0; a
    negative one fell back to the iid variance. The verdict rested on those."""
    import math
    from janus_tseries import Evaluation, Row, compare, diebold_mariano
    from janus_tseries.compare import N_EFF_MIN
    ea = [math.sin(0.7 * k) + 0.3 * math.cos(2.1 * k) for k in range(40)]
    eb = [0.9 * math.sin(0.7 * k + 0.4) - 0.2 * math.cos(1.3 * k) for k in range(40)]
    assert N_EFF_MIN == 5
    assert diebold_mariano(ea[:18], eb[:18], 18) is None        # n / h = 1
    assert diebold_mariano(ea[:18], eb[:18], 19) is None        # h > n
    assert diebold_mariano(ea[:39], eb[:39], 8) is None         # 39 / 8 < 5
    stat, p = diebold_mariano(ea, eb, 1)
    assert abs(stat) < 50 and 0.0 <= p <= 1.0
    # a whole comparison: 35 origins, each with what has come of 24 ahead
    def ev(err):
        return Evaluation([Row("Y", g, h, 0.0, -err[(g + 3 * h) % 40] * math.sqrt(h))
                           for g in range(1, 36) for h in range(1, 25) if g + h <= 36])
    c = compare(ev(ea), ev(eb), "Y")
    for H in c.horizons:
        assert (H.dm is None) == (H.n < 5 * H.h) or H.dm is None
        assert H.dm is None or abs(H.dm) < 50
        if H.n < 5 * H.h:
            assert H.dm is None and H.reading() == "same"
    t = c.table()
    assert "No test with n_eff below 5 (h = 7 to 24)" in t
    assert "the verdict rests on h = " in t
    # and with too few origins for any horizon but the first ones
    few = Evaluation([r for r in ev(ea).rows if r.origin > 32])
    few_b = Evaluation([r for r in ev(eb).rows if r.origin > 32])
    assert "no horizon to rest on" in compare(few, few_b, "Y").table()
