"""Tracking: how abnormal is each new datum, given what was forecast.

The other face of the service (Treadway, J. of Forecasting 13, 1994): it
publishes the recent history of its own one-step errors, and measures each new
datum against the standard deviation of its forecast. A datum beyond two
standard deviations is a signal: something special may have happened, and it
asks for an explanation before the model is touched.

Everything is read from fuf's FORECAST REPORT: the ERR of the observed lines
(observed minus forecast, one step ahead) and the standard deviation of the
first forecast, which is the one-step one, in the same scale. The lines of
fuf's own graph of errors are at two standard deviations too.

What the ERR are depends on the run that wrote the table, and the table does
not say: with the parameters estimated on the whole sample they are residuals;
with the estimation window held and the origin moved (`-estwin E -O g` in the
engines) the ERR after E are errors of true forecasts.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from .evaluation import Evaluation
from .report import ForecastReport

#: beyond this many standard deviations a datum is marked: fuf draws its lines there
BAND = 2.0

#: a stretch of data has too many beyond the band when a model whose standard
#: deviation is that of its errors would show as many with this probability
CALIBRATION = 0.01


def _tail(k: int, n: int, p: float) -> float:
    """P(X >= k) for a binomial (n, p)."""
    return sum(math.comb(n, i) * p ** i * (1.0 - p) ** (n - i) for i in range(k, n + 1))


@dataclass(frozen=True)
class Datum:
    date: str
    err: float                  # observed minus forecast, one step ahead
    z: float                    # err over the one-step standard deviation

    def abnormal(self, band: float = BAND) -> bool:
        return abs(self.z) > band


#: what the flag of a datum that is not final says (Eurostat's)
FLAGS = {"e": "estimated", "p": "provisional"}


@dataclass(frozen=True)
class Advance(Datum):
    """A datum that is not the final figure (a flash estimate), against the
    forecast one step before it. It is tracked, never a forecast origin, and
    it is no part of the record: the final figure will be."""
    flag: str = ""

    @property
    def status(self) -> str:
        return FLAGS.get(self.flag, "not final")


@dataclass
class Track:
    series: str
    origin: str
    sd: float                   # one-step standard deviation, in the scale of ERR
    data: list[Datum] = field(default_factory=list)
    title: str = ""
    advance: list[Advance] = field(default_factory=list)
    flag: str = ""              # of its last datum, when it is not final

    @property
    def last(self) -> Datum:
        return self.data[-1]

    def abnormal(self, band: float = BAND) -> list[Datum]:
        return [d for d in self.data if d.abnormal(band)]

    def calibrated(self, band: float = BAND, level: float = CALIBRATION) -> bool:
        """Are the data beyond the band as few as the model announces?

        One datum beyond two standard deviations is a signal. Many together
        are an EPISODE the model does not know (2020-2023 in prices: the
        pandemic, the war in Ukraine) or a change that has stayed; either
        way, while they last, the bands and the P+ of the model say less
        than they claim. It calls for intervention analysis of the episode
        and a re-estimation with the sample to date, not for discarding the
        model. False when a model whose standard deviation is that of its
        errors (gaussian) would show this many or more with probability
        under `level`.
        """
        return _few(len(self.abnormal(band)), len(self.data), band, level)

    def by_year(self, band: float = BAND) -> list[tuple[int, int, int]]:
        """(year, data beyond the band, data) for each year of the track."""
        out: dict[int, list[int]] = {}
        for d in self.data:
            y = int(d.date.split("/")[-1])
            k = out.setdefault(y, [0, 0])
            k[0] += d.abnormal(band)
            k[1] += 1
        return [(y, k, n) for y, (k, n) in sorted(out.items())]

    def history(self, band: float = BAND, level: float = CALIBRATION) -> str:
        """Year by year, the data beyond the band against what the model
        announces: where an episode begins, and whether it has closed."""
        p = math.erfc(band / math.sqrt(2.0))
        rows = self.by_year(band)
        L = [f"TRACKING HISTORY: {self.title or self.series}",
             f"One-step errors beyond {band:g} SD by year (SD {self.sd:.4f}); "
             "* more than the model announces.", "",
             f"{'YEAR':>6}{'BEYOND':>8}{'OF':>5}{'EXPECTED':>10}"]
        L += [f"{y:>6}{k:>8}{n:>5}{n * p:>10.1f}"
              + ("  *" if not _few(k, n, band, level) else "") for y, k, n in rows]
        bad = [y for y, k, n in rows if not _few(k, n, band, level)]
        L.append("")
        if not bad:
            L.append("No year has more than the model announces.")
        elif rows[-1][0] in bad or (len(rows) > 1 and rows[-2][0] in bad):
            L.append(f"Too many in {_spans(bad)}, and it has NOT closed: an episode "
                     "to intervene, or a change that has stayed; the model asks for "
                     "a re-estimation with the sample to date.")
        else:
            L.append(f"Too many in {_spans(bad)}; it has closed since: an episode "
                     "to intervene before re-estimating over it.")
        return "\n".join(L)


def _few(k: int, n: int, band: float, level: float) -> bool:
    return k < 2 or _tail(k, n, math.erfc(band / math.sqrt(2.0))) >= level


def _spans(years: list[int]) -> str:
    """[2020, 2022, 2023] -> "2020, 2022-2023"."""
    out, i = [], 0
    while i < len(years):
        j = i
        while j + 1 < len(years) and years[j + 1] == years[j] + 1:
            j += 1
        out.append(str(years[i]) if i == j else f"{years[i]}-{years[j]}")
        i = j + 1
    return ", ".join(out)


def track_history(ev: Evaluation, series: str, sd: float, start: tuple[int, int],
                  freq: int = 12, log: bool = True, title: str = "") -> Track:
    """The one-step errors of a rolling-origin evaluation, over `sd`.

    A FORECAST REPORT shows the errors of its last lines only; the evaluation
    has every origin since the estimation window, which is what tells an
    episode from a change that stays. sd: the one-step standard deviation in
    the scale of ERR (`track(report).sd`). start: (year, period) of
    observation 1. log: the model is in logarithms, so the error is the log
    difference in per cent, as fuf writes ERR; otherwise in the units of the
    series.
    """
    if not sd > 0:
        raise ValueError(f"{series}: the standard deviation must be positive")
    data = []
    for r in sorted((r for r in ev.of(series) if r.horizon == 1 and r.actual is not None),
                    key=lambda r: r.origin):
        k = start[1] - 1 + r.origin              # observation origin + 1, from 0
        date = (f"{start[0] + k // freq}" if freq == 1
                else f"{k % freq + 1}/{start[0] + k // freq}")
        if log and (r.actual <= 0 or r.forecast <= 0):
            raise ValueError(f"{series}: logarithms of a value that is not positive")
        e = 100.0 * math.log(r.actual / r.forecast) if log else r.actual - r.forecast
        data.append(Datum(date, e, e / sd))
    if not data:
        raise ValueError(f"{series}: no one-step forecast with its outcome")
    return Track(series, data[-1].date, sd, data, title)


def track(rep: ForecastReport, title: str = "") -> Track:
    """The one-step errors of a FORECAST REPORT over their standard deviation."""
    if not rep.forecasts:
        raise ValueError(f"{rep.series}: the report has no forecast to take the "
                         "one-step standard deviation from")
    first = rep.forecasts[0]
    sd = first.period_sd if first.period_sd is not None else first.level_sd
    if sd is None or not sd > 0:
        raise ValueError(f"{rep.series}: no one-step standard deviation at {first.date}")
    data = [Datum(l.date.strip(), l.err, l.err / sd)
            for l in rep.observed if l.err is not None]
    if not data:
        raise ValueError(f"{rep.series}: no observed line with its ERR")
    return Track(rep.series, rep.origin, sd, data, title)


@dataclass
class Tracking:
    chapter: str
    tracks: list[Track] = field(default_factory=list)
    band: float = BAND

    def abnormal(self) -> list[Track]:
        """The series whose LAST datum is beyond the band."""
        return [t for t in self.tracks if t.last.abnormal(self.band)]

    def uncalibrated(self) -> list[Track]:
        """The series with more data beyond the band than their model announces."""
        return [t for t in self.tracks if not t.calibrated(self.band)]

    def table(self) -> str:
        """One line per series: its last datum, and the abnormal ones before it."""
        name = max([len("SERIES")] + [len(t.title or t.series) for t in self.tracks])
        head = (f"{'SERIES':<{name}}  {'DATE':>8}{'ERR':>10}{'SD':>10}{'ERR/SD':>8}"
                f"     BEYOND {self.band:g} SD BEFORE IT")
        L = [f"TRACKING: {self.chapter}" if self.chapter else "TRACKING",
             "ERR: observed minus forecast, one step ahead; SD: of that forecast. "
             f"* marks a last datum beyond {self.band:g} SD.", "", head, "-" * len(head)]
        for t in self.tracks:
            d = t.last
            before = [x for x in t.data[:-1] if x.abnormal(self.band)]
            L.append((f"{t.title or t.series:<{name}}  {d.date + t.flag:>8}{d.err:>10.4f}"
                      f"{t.sd:>10.4f}{d.z:>8.2f} {'*' if d.abnormal(self.band) else ' '}"
                      f"   {len(before)} of {len(t.data) - 1}"
                      + ("".join(f"  {x.date} ({x.z:+.1f})" for x in before))).rstrip())
            for a in t.advance:
                L.append(f"{'':<{name}}  {a.date + a.flag:>8}{a.err:>10.4f}"
                         f"{t.sd:>10.4f}{a.z:>8.2f} {'*' if a.abnormal(self.band) else ' '}"
                         f"   advance figure ({a.status}), not final")
        for t in self.uncalibrated():
            k, n = len(t.abnormal(self.band)), len(t.data)
            L.append(f"TOO MANY: {t.title or t.series} has {k} of {n} data "
                     f"beyond {self.band:g} SD, where its model announces "
                     f"{n * math.erfc(self.band / math.sqrt(2.0)):.1f} ("
                     + ", ".join(f"{y}: {a} of {b}" for y, a, b in t.by_year(self.band))
                     + "): an episode to intervene or a re-estimation pending.")
        return "\n".join(L)


def advances(rep: ForecastReport, dates: list[tuple[str, str]],
             sd: float) -> list[Advance]:
    """The advance figures of a series from the report of the run that took
    them: the ERR of its last observed lines, which are theirs.

    dates: (date, flag) of each, in order. sd: the one-step standard
    deviation of the series (`track(report).sd`, of the report from the last
    final figure). An advance figure after another has its error from the
    forecast made with the one before it.
    """
    obs = [l for l in rep.observed if l.err is not None][-len(dates):]
    if [l.date.strip() for l in obs] != [d for d, _ in dates]:
        raise ValueError(f"{rep.series}: the report with the advance figures ends "
                         f"at {rep.origin.strip()}, not at {dates[-1][0]}")
    return [Advance(l.date.strip(), l.err, l.err / sd, f) for l, (_, f) in zip(obs, dates)]


def tracking(reports: list[ForecastReport], chapter: str = "",
             titles: dict[str, str] | None = None, band: float = BAND) -> Tracking:
    """The tracking table of a chapter: one line per FORECAST REPORT."""
    titles = titles or {}
    return Tracking(chapter, [track(r, titles.get(r.series, "")) for r in reports], band)
