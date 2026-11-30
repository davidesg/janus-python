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

from .report import ForecastReport

#: beyond this many standard deviations a datum is marked: fuf draws its lines there
BAND = 2.0

#: a model is out of calibration when it has more data beyond the band than a
#: calibrated one would with this probability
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


@dataclass
class Track:
    series: str
    origin: str
    sd: float                   # one-step standard deviation, in the scale of ERR
    data: list[Datum] = field(default_factory=list)
    title: str = ""

    @property
    def last(self) -> Datum:
        return self.data[-1]

    def abnormal(self, band: float = BAND) -> list[Datum]:
        return [d for d in self.data if d.abnormal(band)]

    def calibrated(self, band: float = BAND, level: float = CALIBRATION) -> bool:
        """Are the data beyond the band as few as the model announces?

        One datum beyond two standard deviations is a signal about the
        ECONOMY. Many are a signal about the MODEL: its standard deviation is
        no longer that of its errors, and its bands and its P+ say less than
        they claim. False when a calibrated model (gaussian errors) would
        show this many or more with probability under `level`.
        """
        p = math.erfc(band / math.sqrt(2.0))
        k = len(self.abnormal(band))
        return k < 2 or _tail(k, len(self.data), p) >= level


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
            L.append((f"{t.title or t.series:<{name}}  {d.date:>8}{d.err:>10.4f}"
                      f"{t.sd:>10.4f}{d.z:>8.2f} {'*' if d.abnormal(self.band) else ' '}"
                      f"   {len(before)} of {len(t.data) - 1}"
                      + ("".join(f"  {x.date} ({x.z:+.1f})" for x in before))).rstrip())
        for t in self.uncalibrated():
            k, n = len(t.abnormal(self.band)), len(t.data)
            L.append(f"OUT OF CALIBRATION: {t.title or t.series} has {k} of {n} data "
                     f"beyond {self.band:g} SD, where its model announces "
                     f"{n * math.erfc(self.band / math.sqrt(2.0)):.1f}: its standard "
                     "deviation is no longer that of its errors.")
        return "\n".join(L)


def tracking(reports: list[ForecastReport], chapter: str = "",
             titles: dict[str, str] | None = None, band: float = BAND) -> Tracking:
    """The tracking table of a chapter: one line per FORECAST REPORT."""
    titles = titles or {}
    return Tracking(chapter, [track(r, titles.get(r.series, "")) for r in reports], band)
