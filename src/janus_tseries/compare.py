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

A difference counts at a horizon only when it is BOTH significant
(Diebold-Mariano) and material: the RMSE of B at least 2 % away from that of
A. Significance alone is not enough: over many horizons some test passes on a
ratio of 0.998, and two models that forecast the same are then told apart.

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


def _spans(hs: list[int]) -> str:
    """[1, 2, 3, 7] -> "1 to 3, 7"."""
    out, i = [], 0
    while i < len(hs):
        j = i
        while j + 1 < len(hs) and hs[j + 1] == hs[j] + 1:
            j += 1
        out.append(str(hs[i]) if i == j else f"{hs[i]} to {hs[j]}")
        i = j + 1
    return ", ".join(out)


#: no test under this many independent forecasts (n / h). David, 2 Dec 2026,
#: after a statistic of 1e8 at n / h < 1 on a real case; FC_NEFF_MIN in lib/fcomp
N_EFF_MIN = 5


def diebold_mariano(ea, eb, h: int):
    """Diebold-Mariano (HLN) on two PAIRED error sequences at horizon h, in
    the order of the origins, which is what the HAC variance needs.

    Returns (stat, p), or None when there is no test: fewer than `N_EFF_MIN`
    independent forecasts (n / h), or a HAC variance that is not positive.
    stat > 0: B forecasts better than A.

    Forecasts h steps ahead from consecutive origins share h - 1 data. The
    rectangular HAC with h - 1 lags goes to zero by identity as h approaches
    n (all the autocovariances of a centred series add up to zero), and the
    statistic explodes; and falling back to the iid variance, as this once
    did, ignores the overlap and calls significant what is not. lib/fcomp
    (atsw-gui) holds the same rule.
    """
    la = [x * x for x in ea]
    lb = [x * x for x in eb]
    n = len(la)
    if n < 2 or len(lb) != n or n < N_EFF_MIN * h:
        return None
    d = [x - y for x, y in zip(la, lb)]
    dbar = sum(d) / n
    dc = [x - dbar for x in d]
    lrv = sum(x * x for x in dc) / n
    for k in range(1, min(h, n)):
        lrv += 2.0 * sum(dc[i] * dc[i - k] for i in range(k, n)) / n
    if lrv <= 0.0:
        return None
    stat = dbar / math.sqrt(lrv / n)
    hln = (n + 1.0 - 2.0 * h + h * (h - 1.0) / n) / n
    stat *= math.sqrt(hln if hln > 1e-9 else 1e-9)
    return stat, t_two_sided(stat, n - 1.0)


#: a ratio closer to 1 than this is no difference, whatever its p
MATERIAL = 0.02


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
    dm: float | None = None     # > 0: B forecasts better
    p: float | None = None

    @property
    def n_eff(self) -> float:
        """Non-overlapping blocks: forecasts h steps ahead from consecutive
        origins share h - 1 targets, so about n / h of them are independent."""
        return self.n / self.h

    def reading(self, alpha: float = 0.05, material: float = MATERIAL) -> str:
        """"better", "worse" or "same": B against A at this horizon. It is
        better or worse only when Diebold-Mariano says so at `alpha` AND the
        ratio of the RMSE is at least `material` away from 1."""
        if self.p is None or self.dm is None or self.p >= alpha:
            return "same"
        if abs(self.ratio - 1.0) < material:
            return "same"
        return "better" if self.dm > 0.0 else "worse"


@dataclass
class Comparison:
    series: str
    origins: int                # origins common to both, at h = 1
    horizons: list[Horizon] = field(default_factory=list)
    dropped_a: int = 0          # rows of A with no pair in B
    dropped_b: int = 0
    label_a: str = "A"
    label_b: str = "B"
    complete: int = 0           # origins that have every horizon
    balanced: bool = False      # only those were kept

    def verdict(self, alpha: float = 0.05, material: float = MATERIAL) -> str:
        """The rule of the suite: the larger model B is kept over its
        yardstick A if and only if it forecasts better out of sample.

        "improves": better at some horizon and worse at none.
        "worsens":  worse at some horizon and better at none.
        "mixed":    better at some and worse at others.
        "no gain":  no horizon tells them apart; B is not justified by its
                    forecasts and the simpler A stands.
        """
        r = {H.reading(alpha, material) for H in self.horizons}
        if "better" in r and "worse" in r:
            return "mixed"
        if "better" in r:
            return "improves"
        if "worse" in r:
            return "worsens"
        return "no gain"

    def origins_line(self) -> str:
        """With how many origins each ratio is computed: a case that quotes
        a ratio quotes the n of its row, not the origins of the evaluation."""
        ns = sorted({H.n for H in self.horizons})
        if self.balanced or (ns and ns[0] == ns[-1]):
            return (f"Balanced: every horizon is judged on the same "
                    f"{ns[0] if ns else self.origins} origins.")
        return (f"NOT balanced: each ratio is of the n forecasts of its row "
                f"(from {ns[-1]} at the shortest horizon to {ns[0]} at the "
                f"longest); {self.complete} origins have every horizon. Quote "
                "a ratio with the n of its row.")

    def table(self, alpha: float = 0.05, material: float = MATERIAL) -> str:
        a, b = self.label_a, self.label_b
        w = max(14, len(a) + 7, len(b) + 7)
        L = [f"{self.series}: {b} against {a}, the yardstick. "
             f"{self.origins} origins in common.",
             self.origins_line(),
             "",
             f"{'h':>4}{'n':>5}{'n_eff':>7}{'RMSE ' + a:>{w}}{'RMSE ' + b:>{w}}"
             f"{'ratio':>8}{'DM':>9}{'p':>8}  reading"]
        for H in self.horizons:
            tested = H.dm is not None
            dm = f"{H.dm:9.2f}{H.p:8.4f}" if tested else f"{'-':>9}{'-':>8}"
            L.append(f"{H.h:>4}{H.n:>5}{H.n_eff:>7.1f}{H.rmse_a:>{w}.6f}"
                     f"{H.rmse_b:>{w}.6f}{H.ratio:>8.3f}{dm}  "
                     + (H.reading(alpha, material) if tested else "-"))
        v = self.verdict(alpha, material)
        L += ["", {
            "improves": f"{b} forecasts better than {a} out of sample: it is kept.",
            "worsens": f"{b} forecasts worse than {a} out of sample: it is not kept.",
            "mixed": f"{b} forecasts better than {a} at some horizons and worse at "
                     "others: the horizon of interest decides.",
            "no gain": f"No horizon tells {b} from {a} (Diebold-Mariano at "
                       f"{alpha:g} and an RMSE at least {100 * material:g} % "
                       f"apart): {b} is not justified by its forecasts and "
                       f"{a} stands.",
        }[v]]
        small = [H.h for H in self.horizons if H.reading(alpha, 0.0) != "same"
                 and H.reading(alpha, material) == "same"]
        if small:
            L.append(f"Significant but under {100 * material:g} % of RMSE, so not "
                     f"a difference: h = {', '.join(map(str, small))}.")
        thin = [H.h for H in self.horizons if H.n_eff < N_EFF_MIN]
        tested = [H.h for H in self.horizons if H.dm is not None]
        if thin:
            L.append(f"No test with n_eff below {N_EFF_MIN} (h = {thin[0]}"
                     + (f" to {thin[-1]}" if len(thin) > 1 else "") + "): too few "
                     "independent forecasts. The ratio is shown; the verdict "
                     + (f"rests on h = {_spans(tested)}." if tested
                        else "has no horizon to rest on: more origins are needed."))
        flat = [H.h for H in self.horizons if H.dm is None
                and H.n_eff >= N_EFF_MIN and H.ratio != 1.0]
        if flat:
            L.append(f"No test at h = {_spans(flat)}: the long-run variance of "
                     "the difference does not come out positive there.")
        if self.dropped_a or self.dropped_b:
            L.append(f"Left out, with no pair or no outcome: {self.dropped_a} "
                     f"rows of {a}, {self.dropped_b} of {b}.")
        return "\n".join(L)


SAME = 1e-4     # errors closer than this, relative to the RMSE, are the same


class NotComparable(ValueError):
    """The two evaluations do not score the same thing."""


def compare(a: Evaluation, b: Evaluation, series: str = "",
            series_b: str = "", tol: float = 1e-6,
            labels: tuple[str, str] = ("A", "B"),
            balanced: bool = False) -> Comparison:
    """A, the yardstick, against B, the model under test, on one series.

    The pairs are (origin, horizon), in A's order. Both must have been scored
    against the SAME observed values: where both carry them and they differ by
    more than `tol` (relative), the comparison is refused, because then the
    two are not the same series or not the same data. Where only one carries
    them (drvarma writes none) the other's are used for both.

    balanced: keep only the origins that have EVERY horizon, so that all
    horizons are judged on the same origins (drtran -C writes them so; drvarma
    and drvec roll the origin to the end of the data and n falls with h).
    """
    sa = series or (a.series[0] if len(a.series) == 1 else "")
    if not sa:
        raise NotComparable(f"name the series: A carries {a.series}")
    sb = series_b or (sa if sa in b.series else
                      b.series[0] if len(b.series) == 1 else "")
    if not sb:
        raise NotComparable(f"name the series of B: it carries {b.series}")
    if not series_b and sb != sa and "drtran" not in (a.source, b.source):
        # one series in B, under another name: only a drtran CSV, which names
        # none, is taken on trust; otherwise it would be another series
        raise NotComparable(
            f"A is asked for {sa!r} and B carries only {sb!r}: if it is the "
            "same series under another name, say so by naming B's")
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
        pairs.append((r.horizon, act_a - r.forecast, act_b - o.forecast, r.origin))
    if balanced and pairs:
        H_all = {p[0] for p in pairs}
        have: dict[int, set[int]] = {}
        for p in pairs:
            have.setdefault(p[3], set()).add(p[0])
        pairs = [p for p in pairs if have[p[3]] == H_all]
        if not pairs:
            raise NotComparable("no origin has every horizon: nothing balanced")
    _all = {p[0] for p in pairs}
    _have: dict[int, set[int]] = {}
    for p in pairs:
        _have.setdefault(p[3], set()).add(p[0])
    complete = sum(1 for v in _have.values() if v == _all)
    pairs = [p[:3] for p in pairs]
    if not pairs:
        if all(r.actual is None for r in ra + rb):
            raise NotComparable(
                "neither file carries the observed values (drvarma writes "
                "none): give the file of the series, one value per line")
        raise NotComparable("no (origin, horizon) in common with a known outcome")
    out = Comparison(series=sa, label_a=labels[0], label_b=labels[1],
                     origins=sum(1 for h, *_ in pairs if h == 1),
                     complete=complete, balanced=balanced,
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
        # Two files of the SAME forecasts differ in the last digit they print;
        # a test on that noise would call one of them better. No test then.
        same = max(abs(x - y) for x, y in zip(ea, eb)) <= SAME * max(rmse_a, rmse_b)
        t = None if same else diebold_mariano(ea, eb, h)
        if t is not None:
            H.dm, H.p = t
        out.horizons.append(H)
    return out


def compare_several(yardstick: Evaluation, models: dict[str, Evaluation],
                    series: str = "", label: str = "A",
                    balanced: bool = False) -> list[Comparison]:
    """Each model against the same yardstick, on one series: one Comparison
    per model, in the order given, labelled by its key."""
    return [compare(yardstick, m, series, labels=(label, k), balanced=balanced)
            for k, m in models.items()]


def table_several(cs: list[Comparison], alpha: float = 0.05,
                  material: float = MATERIAL) -> str:
    """The comparisons of `compare_several` side by side: per horizon the
    RMSE of the yardstick and, per model, its ratio with a mark (+ better,
    - worse) where the difference counts; then the verdict of each."""
    if not cs:
        raise ValueError("nothing to tabulate")
    a = cs[0].label_a
    w = max([12] + [len(c.label_b) + 3 for c in cs])
    L = [f"{cs[0].series}: {len(cs)} model{'s' if len(cs) != 1 else ''} against "
         f"{a}, the yardstick. Ratio of "
         f"RMSE over {a}'s; + better, - worse (Diebold-Mariano at {alpha:g} and "
         f"at least {100 * material:g} % apart).", "",
         f"{'h':>4}{'RMSE ' + a:>{max(14, len(a) + 7)}}"
         + "".join(f"{c.label_b:>{w}}" for c in cs)]
    for h in sorted({H.h for c in cs for H in c.horizons}):
        row = {c.label_b: next((H for H in c.horizons if H.h == h), None) for c in cs}
        first = next(H for H in row.values() if H)
        cells = ""
        for c in cs:
            H = row[c.label_b]
            mark = {"better": " +", "worse": " -", "same": "  "}[
                H.reading(alpha, material)] if H else "  "
            cells += (f"{H.ratio:>{w - 2}.3f}{mark}" if H else f"{'-':>{w - 2}}  ")
        L.append(f"{h:>4}{first.rmse_a:>{max(14, len(a) + 7)}.6f}{cells}")
    L.append("")
    says = {"improves": "forecasts better: it is kept",
            "worsens": "forecasts worse: it is not kept",
            "mixed": "better at some horizons and worse at others",
            "no gain": "not told apart: not justified by its forecasts"}
    L += [f"{c.label_b}: {says[c.verdict(alpha, material)]} "
          f"({c.origins} origins)." for c in cs]
    return "\n".join(L)
