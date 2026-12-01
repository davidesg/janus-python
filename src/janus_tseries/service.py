"""The registry of a service: which series, in which chapters, declared how.

A forecasting and tracking service is a periodic operation over many
indicators, and what makes it one is written once: the chapters, and for each
series its title, unit, source and what the analyst declares about its
forecast (the interventions of the model, the assumptions). The engines leave
that heading blank; the registry holds it. A TOML file:

    name = "Spanish economy"

    [[chapter]]
    title = "Prices"

    [[chapter.series]]
    out      = "prices/IPC_ES.out"    # the engine's .out, relative to this file
    series   = "IPC_ES"               # needed only if the .out has several
    title    = "Consumer price index"
    unit     = "2021 = 100"
    source   = "INE"
    comments = "S3/2020 -1.2"

and, at the top, optionally where the service keeps its record:

    archive = "archive"               # a folder, relative to this file

janus reads the FORECAST REPORT of each and writes the bulletin of the origin:
per chapter, the tracking of the last datum and the summary table.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field

from .archive import archive_reports
from .report import ForecastReport, read_reports
from .summary import Summary, summary_row
from .tracking import BAND, Tracking, track

try:
    import tomllib as _toml
except ImportError:                     # Python 3.10
    import tomli as _toml


@dataclass
class Entry:
    out: str
    series: str = ""
    title: str = ""
    unit: str = ""
    source: str = ""
    comments: str = ""
    report: ForecastReport | None = None

    @property
    def name(self) -> str:
        return self.title or self.series


@dataclass
class Chapter:
    title: str
    entries: list[Entry] = field(default_factory=list)

    def summary(self) -> Summary:
        return Summary(self.title, [summary_row(e.report, e.title, e.comments)
                                    for e in self.entries])

    def tracking(self, band: float = BAND) -> Tracking:
        return Tracking(self.title, [track(e.report, e.title) for e in self.entries],
                        band)


@dataclass
class Service:
    name: str
    chapters: list[Chapter] = field(default_factory=list)
    path: str = ""
    archive_root: str = ""

    def archive(self, root: str = "", band: float = BAND) -> list[tuple[str, str, bool]]:
        """Put the report of every series, and the bulletin, on record.

        root: the folder of the archive; the registry's `archive` when empty.
        Nothing on record is rewritten (see `archive_reports`). Returns
        (series, origin, new) for each series.
        """
        root = root or self.archive_root
        if not root:
            raise ValueError("no archive: give its folder, or write `archive = "
                             "\"FOLDER\"` at the top of the registry")
        return archive_reports(root, [e.report for c in self.chapters
                                      for e in c.entries], self.bulletin(band))

    def origins(self) -> list[str]:
        """The forecast origins of its series, each once, in order of appearance."""
        seen: list[str] = []
        for c in self.chapters:
            for e in c.entries:
                o = e.report.origin.strip()
                if o not in seen:
                    seen.append(o)
        return seen

    def signals(self, band: float = BAND) -> list[tuple[str, str, float]]:
        """(chapter, series, ERR/SD) of every last datum beyond the band."""
        return [(c.title, t.title or t.series, t.last.z)
                for c in self.chapters for t in c.tracking(band).abnormal()]

    def uncalibrated(self, band: float = BAND) -> list[tuple[str, str, int, int]]:
        """(chapter, series, data beyond the band, data) of every series with
        more of them than its model announces."""
        return [(c.title, t.title or t.series, len(t.abnormal(band)), len(t.data))
                for c in self.chapters for t in c.tracking(band).uncalibrated()]

    def bulletin(self, band: float = BAND) -> str:
        """The bulletin of the origin: signals first, then chapter by chapter."""
        o = self.origins()
        L = [self.name, "=" * len(self.name),
             "Forecast origin: " + (o[0] if len(o) == 1 else ", ".join(o)
                                    + "  (the series do NOT share one origin)"), ""]
        s = self.signals(band)
        L += [f"SIGNALS: {len(s)} last datum beyond {band:g} SD" if len(s) == 1
              else f"SIGNALS: {len(s)} last data beyond {band:g} SD"]
        L += [f"  {ch}: {name} ({z:+.1f} SD)" for ch, name, z in s] + [""]
        u = self.uncalibrated(band)
        if u:
            L += [f"TOO MANY DATA BEYOND {band:g} SD: {len(u)} series (more than their "
                  "model announces: an episode to intervene or a re-estimation "
                  "pending; meanwhile bands and P+ say less than they claim)"]
            L += [f"  {ch}: {name} ({k} of {n})" for ch, name, k, n in u] + [""]
        for c in self.chapters:
            L += [c.tracking(band).table(), "", c.summary().table(), ""]
            decl = [(e.name, e.unit, e.source) for e in c.entries if e.unit or e.source]
            if decl:
                w = max(len(n) for n, _, _ in decl)
                L += [f"{n:<{w}}  {u or '-'} · {src or '-'}" for n, u, src in decl] + [""]
        return "\n".join(L).rstrip()


def read_service(path: str) -> Service:
    """A service from its registry, with the FORECAST REPORT of every series."""
    with open(path, "rb") as fh:
        try:
            raw = _toml.load(fh)
        except _toml.TOMLDecodeError as e:
            raise ValueError(f"{path}: not a registry ({e})") from None
    here = os.path.dirname(os.path.abspath(path))
    svc = Service(str(raw.get("name", "")) or os.path.basename(path), path=path)
    if raw.get("archive"):
        svc.archive_root = os.path.join(here, str(raw["archive"]))
    for c in raw.get("chapter", []):
        ch = Chapter(str(c.get("title", "")))
        for s in c.get("series", []):
            if "out" not in s:
                raise ValueError(f"{path}: a series of {ch.title!r} without its `out`")
            known = {"out", "series", "title", "unit", "source", "comments"}
            if set(s) - known:
                raise ValueError(f"{path}: {sorted(set(s) - known)} is not a key of "
                                 f"a series (they are {sorted(known)})")
            e = Entry(**{k: str(v) for k, v in s.items()})
            reps = read_reports(os.path.join(here, e.out))
            if e.series:
                reps = [r for r in reps if r.series == e.series]
                if not reps:
                    raise ValueError(f"{path}: no FORECAST REPORT of {e.series!r} "
                                     f"in {e.out}")
            elif len(reps) > 1:
                raise ValueError(f"{path}: {e.out} has {len(reps)} series "
                                 f"({', '.join(r.series for r in reps)}): say which "
                                 "with `series`")
            e.report, e.series = reps[0], reps[0].series
            ch.entries.append(e)
        if not ch.entries:
            raise ValueError(f"{path}: the chapter {ch.title!r} has no series")
        svc.chapters.append(ch)
    if not svc.chapters:
        raise ValueError(f"{path}: a registry with no chapter")
    return svc
