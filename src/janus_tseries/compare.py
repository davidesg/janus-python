"""Two models face to face, by their out-of-sample errors.

The rule is the suite's (engines/drtran/docs/FORECAST_DIAGNOSIS.md): a model
is kept over its yardstick if and only if it forecasts better out of sample.
A is the yardstick (the univariate models, or the model one already has), B
the model under test, both scored on the SAME origins with their parameters
held. Per horizon: the RMSE of each, the ratio B/A, and the Diebold-Mariano
test of equal predictive ability: quadratic loss, a rectangular HAC variance
up to lag h - 1, and the small-sample correction of Harvey, Leybourne and
Newbold (1997), with the t of N - 1 degrees of freedom.

ratio < 1 and DM > 0 say the same thing: B forecasts better than A.

This is `lib/fcomp` of the suite (atsw-gui), line for line, and gives its
numbers: tests/test_compare.py holds it to them.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from .evaluation import Evaluation


def _betacf(a: float, b: float, x: float) -> float:
    """Continued fraction of the incomplete beta (Lentz)."""
    tiny = 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    d = 1.0 / (d if abs(d) > tiny else tiny)
    h = d
    for m in range(1, 400):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > tiny else tiny)
        c = 1.0 + aa / c
        c = c if abs(c) > tiny else tiny
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > tiny else tiny)
        c = 1.0 + aa / c
        c = c if abs(c) > tiny else tiny
        de = d * c
        h *= de
        if abs(de - 1.0) < 1e-15:
            break
    return h


def _betainc(a: float, b: float, x: float) -> float:
    """Regularised incomplete beta I_x(a, b)."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    ln = (math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
          + a * math.log(x) + b * math.log1p(-x))
    if x < (a + 1.0) / (a + b + 2.0):
        return math.exp(ln) * _betacf(a, b, x) / a
    return 1.0 - math.exp(ln) * _betacf(b, a, 1.0 - x) / b


def t_two_sided(t: float, df: float) -> float:
    """P(|T| > |t|) for Student's t with `df` degrees of freedom."""
    return _betainc(df / 2.0, 0.5, df / (df + t * t))


def diebold_mariano(ea, eb, h: int):
    """Diebold-Mariano (HLN) on two PAIRED error sequences at horizon h, in
    the order of the origins, which is what the HAC variance needs.

    Returns (stat, p), or None when n < 2 or the variance is degenerate.
    stat > 0: B forecasts better than A.
    """
    la = [x * x for x in ea]
    lb = [x * x for x in eb]
    n = len(la)
    if n < 2 or len(lb) != n:
        return None
    d = [x - y for x, y in zip(la, lb)]
    dbar = sum(d) / n
    dc = [x - dbar for x in d]
    lrv = sum(x * x for x in dc) / n
    l0 = lrv
    for k in range(1, min(h, n)):
        lrv += 2.0 * sum(dc[i] * dc[i - k] for i in range(k, n)) / n
    if lrv <= 0.0:                     # degenerate: fall back to the iid one
        lrv = l0
    if lrv <= 0.0:
        return None
    stat = dbar / math.sqrt(lrv / n)
    hln = (n + 1.0 - 2.0 * h + h * (h - 1.0) / n) / n
    stat *= math.sqrt(hln if hln > 1e-9 else 1e-9)
    return stat, t_two_sided(stat, n - 1.0)


@dataclass
class Horizon:
    h: int
    n: int                      # pairs (origin, h) that enter
    rmse_a: float
    rmse_b: float
    mae_a: float
    mae_b: float
    bias_a: float               # mean of observed - forecast
    bias_b: float
    ratio: float                # rmse_b / rmse_a
    dm: float | None = None
    p: float | None = None


@dataclass
class Comparison:
    series: str
    origins: int                # origins common to both, at h = 1
    horizons: list[Horizon] = field(default_factory=list)
    dropped_a: int = 0          # rows of A with no pair in B
    dropped_b: int = 0


class NotComparable(ValueError):
    """The two evaluations do not score the same thing."""


def compare(a: Evaluation, b: Evaluation, series: str = "",
            series_b: str = "", tol: float = 1e-6) -> Comparison:
    """A, the yardstick, against B, the model under test, on one series.

    The pairs are (origin, horizon), in A's order. Both must have been scored
    against the SAME observed values: where both carry them and they differ by
    more than `tol` (relative), the comparison is refused, because then the
    two are not the same series or not the same data.
    """
    sa = series or (a.series[0] if len(a.series) == 1 else "")
    if not sa:
        raise NotComparable(f"name the series: A carries {a.series}")
    sb = series_b or (sa if sa in b.series else
                      b.series[0] if len(b.series) == 1 else "")
    if not sb:
        raise NotComparable(f"name the series of B: it carries {b.series}")
    ra, rb = a.of(sa), b.of(sb)
    if not ra or not rb:
        raise NotComparable(f"no rows for {sa!r} in A or {sb!r} in B")
    kb = {(r.origin, r.horizon): r for r in rb}
    pairs = []
    for r in ra:
        o = kb.get((r.origin, r.horizon))
        if o is None:
            continue
        act_a = r.actual if r.actual is not None else o.actual
        act_b = o.actual if o.actual is not None else r.actual
        if act_a is None:
            continue                        # nobody knows what happened
        if abs(act_a - act_b) > tol * max(1.0, abs(act_a)):
            raise NotComparable(
                f"origin {r.origin}, h = {r.horizon}: A was scored against "
                f"{act_a} and B against {act_b}; they are not the same data")
        pairs.append((r.horizon, act_a - r.forecast, act_b - o.forecast))
    if not pairs:
        raise NotComparable("no (origin, horizon) in common with a known outcome")
    out = Comparison(series=sa,
                     origins=sum(1 for h, *_ in pairs if h == 1),
                     dropped_a=len(ra) - len(pairs), dropped_b=len(rb) - len(pairs))
    for h in sorted({h for h, *_ in pairs}):
        ea = [x for hh, x, _y in pairs if hh == h]
        eb = [y for hh, _x, y in pairs if hh == h]
        n = len(ea)
        rmse_a = math.sqrt(sum(x * x for x in ea) / n)
        rmse_b = math.sqrt(sum(x * x for x in eb) / n)
        H = Horizon(h=h, n=n, rmse_a=rmse_a, rmse_b=rmse_b,
                    mae_a=sum(abs(x) for x in ea) / n,
                    mae_b=sum(abs(x) for x in eb) / n,
                    bias_a=sum(ea) / n, bias_b=sum(eb) / n,
                    ratio=rmse_b / rmse_a if rmse_a > 0.0 else 0.0)
        t = diebold_mariano(ea, eb, h)
        if t is not None:
            H.dm, H.p = t
        out.horizons.append(H)
    return out
