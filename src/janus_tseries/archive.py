"""The archive of a service, and the record of its own errors.

A service publishes its forecasts BEFORE the datum is known, and what makes
them credible is that they stay on record (Treadway, J. of Forecasting 13,
1994: the service shows the recent history of its own errors). The archive
keeps the FORECAST REPORT of every series at every origin, as the engine
wrote it, and never rewrites one:

    ARCHIVE/
        IPC_ES/2026-09.out      the report of IPC_ES from the origin 9/2026
        IPC_ES/2026-10.out
        IPC_ES/advance/2026-11.e.out    the run that took the advance figure
                                of 11/2026 (flag e): no forecast of the service
        bulletins/2026-10.txt   the bulletin of 10/2026, once it is complete
        bulletins/2026-11.e.txt the provisional edition of 11/2026

The figures of a period do not arrive together. Each report is kept when it
arrives; the bulletin of a period is put together FROM the archive and is on
record once every series of the service has its report of that period.

The record is read back from it: each archived forecast against the datum
that came later, which is the observed line of a later report of the same
series. By horizon: how many, the mean error, the RMSE against the standard
deviation the model announced, and how many fell beyond the band. janus
computes no forecast here either: both numbers were written by the engines.
"""
from __future__ import annotations

import math
import os
import re
from dataclasses import dataclass, field

from .report import ForecastReport, read_reports
from .summary import _period_year
from .tracking import BAND, CALIBRATION, _few

_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*\Z")
_FILE = re.compile(r"(\d{4})(?:-(\d{2}))?\.out\Z")
#: the engines write the table with four decimals
_ROUND = 1e-4


def _key(date: str) -> tuple[int, int]:
    """("10/2026") -> (2026, 10); an annual date ("1911") -> (1911, 1)."""
    p, y = _period_year(date.strip())
    return y, p


def _stem(date: str) -> str:
    y, p = _key(date)
    return f"{y:04d}-{p:02d}" if "/" in date else f"{y:04d}"


def _path(root: str, rep: ForecastReport) -> str:
    if not _NAME.match(rep.series):
        raise ValueError(f"{rep.series!r} cannot name a folder of the archive")
    return os.path.join(root, rep.series, _stem(rep.origin) + ".out")


def archive_reports(root: str, reports: list[ForecastReport]) -> list[tuple[str, str, bool]]:
    """Keep each report under its series and origin; never rewrite one.

    A report already on record and identical is left as it is. One on record
    that DIFFERS stops everything before anything is written: the forecast
    made from that origin was published, and a revision of the data or of the
    model does not replace it. Returns (series, origin, new) for each report.
    """
    todo: list[tuple[str, str]] = []
    out: list[tuple[str, str, bool]] = []
    clash: list[str] = []
    seen: dict[str, str] = {}
    for r in reports:
        if not r.text:
            raise ValueError(f"{r.series}: a report with no text to keep")
        p = _path(root, r)
        if seen.setdefault(p, r.text) != r.text:    # before anything is written
            raise ValueError(f"two different reports of {r.series} from "
                             f"{r.origin.strip()}: two series of the service "
                             "have the same name. The name is the one in the "
                             "file of each model: give each its own")
        new = _fresh(p, r.text, clash)
        if new and (p, r.text) not in todo:
            todo.append((p, r.text))
        out.append((r.series, r.origin.strip(), new))
    if clash:
        raise ValueError("already on record and different: " + ", ".join(clash)
                         + ". What was published from an origin is not rewritten; "
                         "if the data or the model changed, that is the forecast "
                         "of a later origin.")
    for p, text in todo:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "x", encoding="utf-8") as fh:
            fh.write(text)
    return out


def keep_bulletin(root: str, period: str, text: str, flag: str = "") -> bool:
    """Keep the bulletin of a period, unless one is on record already: the
    bulletin of a period is the one issued first. True when it is kept now.
    flag: of a provisional edition (made with a figure that is not final),
    kept next to the definitive one, YYYY-PP.FLAG.txt."""
    if flag and not re.fullmatch(r"[a-z]+", flag):
        raise ValueError(f"{flag!r} is not the flag of a provisional edition")
    p = os.path.join(root, "bulletins", _stem(period) + (f".{flag}" if flag else "")
                     + ".txt")
    if os.path.exists(p):
        return False
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "x", encoding="utf-8") as fh:
        fh.write(text.rstrip() + "\n")
    return True


def keep_advance(root: str, rep: ForecastReport, flag: str) -> bool:
    """Keep the report of the run that took the advance figures of a series
    (its last datum is one, with this flag), unless one is on record
    already: an advance figure is the one issued first. It lies apart from
    the reports of the service, and the record does not read it: the record
    is made of final figures. True when it is kept now."""
    if not re.fullmatch(r"[a-z]+", flag):
        raise ValueError(f"{flag!r} is not the flag of an advance figure")
    p = os.path.join(os.path.dirname(_path(root, rep)), "advance",
                     f"{_stem(rep.origin)}.{flag}.out")
    if os.path.exists(p):
        return False
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "x", encoding="utf-8") as fh:
        fh.write(rep.text)
    return True


def _fresh(path: str, text: str, clash: list[str]) -> bool:
    if not os.path.exists(path):
        return True
    with open(path, encoding="utf-8", errors="replace") as fh:
        if fh.read() != text:
            clash.append(path)
    return False


@dataclass(frozen=True)
class Outcome:
    origin: str
    date: str
    horizon: int
    forecast: float
    sd: float
    actual: float
    err: float                  # observed minus forecast, in the scale of fuf

    @property
    def z(self) -> float:
        return self.err / self.sd


@dataclass(frozen=True)
class HorizonRecord:
    horizon: int
    n: int
    bias: float                 # mean error
    rmse: float
    sd: float                   # what the model announced (root mean square)
    beyond: int                 # errors beyond the band

    @property
    def ratio(self) -> float:
        """RMSE over the announced standard deviation: 1 when the model is
        as wrong as it says."""
        return self.rmse / self.sd


@dataclass
class Record:
    series: str
    log: bool
    outcomes: list[Outcome] = field(default_factory=list)
    origins: int = 0            # reports on record
    band: float = BAND

    def horizons(self) -> list[HorizonRecord]:
        out = []
        for h in sorted({o.horizon for o in self.outcomes}):
            e = [o for o in self.outcomes if o.horizon == h]
            n = len(e)
            out.append(HorizonRecord(
                h, n, sum(o.err for o in e) / n,
                math.sqrt(sum(o.err ** 2 for o in e) / n),
                math.sqrt(sum(o.sd ** 2 for o in e) / n),
                sum(abs(o.z) > self.band for o in e)))
        return out

    def table(self, level: float = CALIBRATION) -> str:
        p = math.erfc(self.band / math.sqrt(2.0))
        unit = "per cent (logarithms)" if self.log else "units of the series"
        head = (f"{'H':>3}{'N':>5}{'BIAS':>10}{'RMSE':>10}{'SD':>10}{'RMSE/SD':>9}"
                f"{'BEYOND':>8}{'EXPECTED':>10}")
        L = [f"RECORD OF THE SERVICE: {self.series}",
             f"{self.origins} origins on record. Error: observed minus forecast, "
             f"in {unit}.",
             f"SD: what the model announced. BEYOND: errors beyond {self.band:g} SD; "
             "* more than the model announces.", "", head, "-" * len(head)]
        for r in self.horizons():
            L.append(f"{r.horizon:>3}{r.n:>5}{r.bias:>10.4f}{r.rmse:>10.4f}{r.sd:>10.4f}"
                     f"{r.ratio:>9.2f}{r.beyond:>8}{r.n * p:>10.1f}"
                     + ("  *" if not _few(r.beyond, r.n, self.band, level) else ""))
        if not self.outcomes:
            L.append("No forecast on record has met its datum yet.")
        return "\n".join(L)


@dataclass
class Pooled:
    """The record of several series together: a chapter, or the service.

    The series have different units and risks, so their errors are pooled
    over the standard deviation each forecast announced (Z = ERR/SD): the
    mean of Z is the common bias, in standard deviations, and its root mean
    square is 1 when the models, together, are as wrong as they say.
    """
    name: str
    records: list[Record] = field(default_factory=list)
    band: float = BAND

    def horizons(self) -> list[tuple[int, int, int, float, float, int]]:
        """(horizon, series with an outcome, N, mean Z, RMS Z, beyond)."""
        out = []
        for h in sorted({o.horizon for r in self.records for o in r.outcomes}):
            by = [[o.z for o in r.outcomes if o.horizon == h] for r in self.records]
            z = [x for b in by for x in b]
            out.append((h, sum(1 for b in by if b), len(z), sum(z) / len(z),
                        math.sqrt(sum(x * x for x in z) / len(z)),
                        sum(abs(x) > self.band for x in z)))
        return out

    def table(self, level: float = CALIBRATION) -> str:
        p = math.erfc(self.band / math.sqrt(2.0))
        head = (f"{'H':>3}{'SERIES':>8}{'N':>6}{'MEAN Z':>10}{'RMS Z':>9}"
                f"{'BEYOND':>8}{'EXPECTED':>10}")
        L = [f"RECORD OF THE SERVICE: {self.name}",
             f"{len(self.records)} series together. Z: error over the standard "
             "deviation its forecast announced.",
             "RMS Z: 1 when the models are as wrong as they say. BEYOND: errors "
             f"beyond {self.band:g} SD; * more than the models announce.", "",
             head, "-" * len(head)]
        for h, k, n, m, r, b in self.horizons():
            L.append(f"{h:>3}{k:>8}{n:>6}{m:>10.2f}{r:>9.2f}{b:>8}{n * p:>10.1f}"
                     + ("  *" if not _few(b, n, self.band, level) else ""))
        if not any(r.outcomes for r in self.records):
            L.append("No forecast on record has met its datum yet.")
        return "\n".join(L)


@dataclass
class Archive:
    root: str
    reports: dict[str, list[ForecastReport]] = field(default_factory=dict)

    def at(self, series: str, period: str) -> ForecastReport | None:
        """The report of `series` from the origin `period`, if on record."""
        for r in self.reports.get(series, []):
            if _key(r.origin) == _key(period):
                return r
        return None

    def record(self, series: str, band: float = BAND) -> Record:
        """Every archived forecast of `series` against the datum that came."""
        if series not in self.reports:
            raise ValueError(f"{self.root}: no {series!r} on record (there are "
                             f"{', '.join(sorted(self.reports)) or 'none'})")
        reps = self.reports[series]
        seen: dict[tuple[int, int], float] = {}
        for r in reps:                               # later reports last: a
            for l in r.observed:                     # revised datum replaces
                seen[_key(l.date)] = l.level
        log = _in_logs(reps)
        rec = Record(series, log, origins=len(reps), band=band)
        for r in reps:
            for h, l in enumerate(r.forecasts, 1):
                a = seen.get(_key(l.date))
                if a is None or l.level_sd is None or not l.level_sd > 0:
                    continue
                if log and (a <= 0 or l.level <= 0):
                    raise ValueError(f"{series}: logarithms of a value that is "
                                     "not positive")
                e = 100.0 * math.log(a / l.level) if log else a - l.level
                rec.outcomes.append(Outcome(r.origin.strip(), l.date.strip(), h,
                                            l.level, l.level_sd, a, e))
        return rec


    def pooled(self, series: list[str], name: str = "",
               band: float = BAND) -> Pooled:
        """The record of `series` together (see `Pooled`). Those with no
        report on record are left out."""
        return Pooled(name, [self.record(s, band) for s in series
                             if s in self.reports], band)


def _in_logs(reps: list[ForecastReport]) -> bool:
    """Is the table of a model in logarithms? fuf writes the variation over
    one period as 100 times the difference of logarithms then, and as the
    plain difference with no transformation; the observed lines tell which.
    With another Box-Cox transformation the standard deviations are in the
    transformed scale and the levels are not: no record can be read."""
    as_log = as_level = slack_log = 0.0
    n = 0
    for r in reps:
        o = r.observed
        for a, b in zip(o, o[1:]):
            if b.period is None:
                continue
            n += 1
            as_level += abs(b.period - (b.level - a.level))
            if a.level > 0 and b.level > 0:
                as_log += abs(b.period - 100.0 * math.log(b.level / a.level))
                slack_log += 100.0 * _ROUND / min(a.level, b.level)
            else:
                as_log = math.inf
    if not n:
        raise ValueError(f"{reps[0].series}: no observed variation to tell the "
                         "scale of the table from")
    log = as_log < as_level
    # four decimals in the table: each level and the variation are rounded
    if (as_log > 1.5 * slack_log + n * _ROUND) if log else (as_level > 2 * n * _ROUND):
        raise ValueError(f"{reps[0].series}: the variations of the table are neither "
                         "differences of the levels nor of their logarithms (another "
                         "Box-Cox transformation?): its record cannot be read")
    return log


def read_archive(root: str) -> Archive:
    """The archive of a service: every report on record, by series, in order
    of origin."""
    if not os.path.isdir(root):
        raise ValueError(f"{root}: not an archive (no such folder)")
    arc = Archive(root)
    for name in sorted(os.listdir(root)):
        d = os.path.join(root, name)
        if name == "bulletins" or not os.path.isdir(d):
            continue
        reps = []
        for f in sorted(os.listdir(d)):
            if not _FILE.match(f):
                continue
            mine = [r for r in read_reports(os.path.join(d, f)) if r.series == name]
            if len(mine) != 1 or _stem(mine[0].origin) + ".out" != f:
                raise ValueError(f"{os.path.join(d, f)}: not the report of {name} "
                                 "from the origin its name says")
            reps.append(mine[0])
        if reps:
            arc.reports[name] = sorted(reps, key=lambda r: _key(r.origin))
    if not arc.reports:
        raise ValueError(f"{root}: an archive with no report on record")
    return arc
