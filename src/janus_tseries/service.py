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
    page     = "prices/IPC_ES.png"    # the page the engine drew, if any: a
                                      # file relative to this one, or a URL
    case     = "models/IPC_ES/case/IPC_ES.md"   # its analysis written up, if
                                      # any: the bulletin links to its page

A series the cycle forecasts (see `cycle`) declares, instead of `out`, its
`model` (fuf's input of the estimation window) and its `data` (to date).

and, at the top, optionally where the service keeps its record:

    archive = "archive"               # a folder, relative to this file

and what the cycle does with the last data that are not final (a column
`flag` in `data`):

    provisional = "track"             # the default: a provisional edition
                                      # with them, next to the definitive
                                      # one of the last final figure;
                                      # "skip" leaves them out, "use" takes
                                      # them as data like the others

janus reads the FORECAST REPORT of each and writes the bulletin of the origin:
per chapter, the tracking of the last datum and the summary table. As text
(`Service.bulletin`) or as a page of HTML (`Service.html`, `Service.write_html`).
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field, replace

from . import page as _page
from . import cycle as _cycle
from .archive import (_key, _stem, archive_reports, keep_advance, keep_bulletin,
                      read_archive)
from .report import ForecastReport, read_reports
from .summary import Summary, summary_row
from .tracking import BAND, Advance, Tracking, advances, track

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
    page: str = ""
    case: str = ""              # its analysis written up (see `case`)
    model: str = ""             # fuf's input of the estimation window, and
    data: str = ""              # the series to date: the cycle writes `out`
    report: ForecastReport | None = None
    advance: list[Advance] = field(default_factory=list)
    advance_report: ForecastReport | None = None    # of the run that took them
    advance_page: str = ""      # the page fuf drew in that run
    flag: str = ""              # of its last datum: a provisional edition

    @property
    def name(self) -> str:
        return self.title or self.series


@dataclass
class Chapter:
    title: str
    entries: list[Entry] = field(default_factory=list)

    def summary(self) -> Summary:
        return Summary(self.title, [replace(summary_row(e.report, e.title,
                                                        e.comments), flag=e.flag)
                                    for e in self.entries])

    def tracking(self, band: float = BAND) -> Tracking:
        return Tracking(self.title, [replace(track(e.report, e.title),
                                             advance=e.advance, flag=e.flag)
                                     for e in self.entries], band)


@dataclass
class Archived:
    """What a call to `Service.archive` did."""
    series: list[tuple[str, str, bool]]     # (series, origin, new)
    bulletins: list[tuple[str, str]]        # (period, "kept" | "already on
                                            # record" | "partial: N of M series")
    advance: list[tuple[str, str, str, bool]] = field(default_factory=list)
                                            # (series, date, flag, new)


@dataclass
class Service:
    name: str
    chapters: list[Chapter] = field(default_factory=list)
    path: str = ""
    archive_root: str = ""
    work_root: str = ""         # where the cycle works, a folder per origin
    period: str = ""            # set when put together from the archive
    edition: str = ""           # the flag of a provisional edition
    definitive: str = ""        # and the origin of the last definitive one
    missing: list[tuple[str, str, str]] = field(default_factory=list)

    def _root(self, root: str) -> str:
        root = root or self.archive_root
        if not root:
            raise ValueError("no archive: give its folder, or write `archive = "
                             "\"FOLDER\"` at the top of the registry")
        return root

    def _page_at(self, e: Entry, period: str) -> str:
        """The page of a series of the cycle is that of the origin asked for."""
        if not e.model:
            return e.page
        stem = os.path.splitext(os.path.basename(e.model))[0]
        page = os.path.join(self.work_root, _stem(period), stem + ".pdf")
        return page if os.path.exists(page) else ""

    @property
    def complete(self) -> bool:
        return not self.missing

    def provisional(self) -> "Service | None":
        """The provisional edition: the service with its advance figures.

        A service says what it expects when a figure arrives, final or not.
        Each series with an advance figure is here with the forecast made
        from it (the report of the run that took it), its date marked with
        the flag; the others as they are. It is another edition, not a
        replacement: the definitive one is made with the final figure, and
        only that one enters the record. None when no figure is in advance.
        """
        if not self.advances():
            return None
        last = max((a for c in self.chapters for e in c.entries for a in e.advance),
                   key=lambda a: _key(a.date))
        svc = Service(self.name, path=self.path, archive_root=self.archive_root,
                      work_root=self.work_root, edition=last.flag,
                      definitive=max(self.origins(), key=_key))
        for c in self.chapters:
            svc.chapters.append(Chapter(c.title, [
                replace(e, report=e.advance_report, advance=[], advance_report=None,
                        flag=e.advance[-1].flag, page=e.advance_page)
                if e.advance else e for e in c.entries]))
        return svc

    def at(self, period: str, root: str = "") -> "Service":
        """The service at one period, put together from the archive.

        Each series with its report from the origin `period` ("5/2026"), as
        on record. Those without one are left out and listed in `missing`:
        (chapter, series, the last origin on record or ""). The figures of a
        period arrive on different days: until the last one does, this is a
        partial bulletin, and it says so.
        """
        arc = read_archive(self._root(root))
        _key(period)                                # a date, or it raises
        svc = Service(self.name, path=self.path, archive_root=self.archive_root,
                      work_root=self.work_root, period=period.strip())
        for c in self.chapters:
            ch = Chapter(c.title)
            for e in c.entries:
                r = arc.at(e.series, period)
                if r is None:
                    on = arc.reports.get(e.series, [])
                    svc.missing.append((c.title, e.name,
                                        on[-1].origin.strip() if on else ""))
                else:                               # its advance figures are
                    now = _key(e.report.origin) == _key(period)     # of now
                    ch.entries.append(replace(
                        e, report=r, page=self._page_at(e, period),
                        advance=e.advance if now else [],
                        advance_report=e.advance_report if now else None))
            if ch.entries:
                svc.chapters.append(ch)
        return svc

    def archive(self, root: str = "", band: float = BAND) -> "Archived":
        """Put the report of every series on record, and the bulletin of each
        period that is complete with them.

        root: the folder of the archive; the registry's `archive` when empty.
        No report on record is rewritten (see `archive_reports`). Call it
        whenever a figure arrives: the reports already kept are left, and the
        bulletin of a period is kept in the call that brings its last series.
        """
        root = self._root(root)
        done = archive_reports(root, [e.report for c in self.chapters
                                      for e in c.entries])
        total = sum(len(c.entries) for c in self.chapters)
        bulletins = []
        for period in sorted({o for _, o, _ in done}, key=_key):
            at = self.at(period, root)
            if not at.complete:
                state = f"partial: {total - len(at.missing)} of {total} series"
            elif keep_bulletin(root, period, at.bulletin(band)):
                state = "kept"
            else:
                state = "already on record"
            bulletins.append((period, state))
        adv = [(e.series, e.advance[-1].date, e.advance[-1].flag,
                keep_advance(root, e.advance_report, e.advance[-1].flag))
               for c in self.chapters for e in c.entries if e.advance]
        prov = self.provisional()
        if prov is not None:
            q = max(prov.origins(), key=_key)
            bulletins.append((f"{q} {prov.edition}", "provisional edition, "
                              + ("kept" if keep_bulletin(root, q, prov.bulletin(band),
                                                         prov.edition)
                                 else "already on record")))
        return Archived(done, bulletins, adv)

    def record(self, root: str = "", band: float = BAND) -> list:
        """The record of the service from its archive: one `Pooled` per
        chapter with more than one series, then one for the whole service."""
        arc = read_archive(self._root(root))
        out = [arc.pooled([e.series for e in c.entries], c.title, band)
               for c in self.chapters if len(c.entries) > 1]
        if len(self.chapters) > 1 or not out:
            out.append(arc.pooled([e.series for c in self.chapters
                                   for e in c.entries], self.name, band))
        return out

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

    def advances(self) -> list[tuple[str, str, str, str, float]]:
        """(chapter, series, date, flag, ERR/SD) of every advance figure: a
        datum that is not final, against the forecast one step before it."""
        return [(c.title, e.name, a.date, a.flag, a.z)
                for c in self.chapters for e in c.entries for a in e.advance]

    def uncalibrated(self, band: float = BAND) -> list[tuple[str, str, int, int]]:
        """(chapter, series, data beyond the band, data) of every series with
        more of them than its model announces."""
        return [(c.title, t.title or t.series, len(t.abnormal(band)), len(t.data))
                for c in self.chapters for t in c.tracking(band).uncalibrated()]

    def bulletin(self, band: float = BAND) -> str:
        """The bulletin of the origin: signals first, then chapter by chapter."""
        o = self.origins()
        L = [self.name, "=" * len(self.name)]
        if self.period:
            n = sum(len(c.entries) for c in self.chapters)
            L += [f"Forecast origin: {self.period}"]
            if self.missing:
                L += [f"PARTIAL: {n} of {n + len(self.missing)} series have their "
                      f"figure of {self.period}. Still to come:"]
                L += [f"  {ch}: {name} (" + (f"on record up to {last}" if last
                                             else "nothing on record") + ")"
                      for ch, name, last in self.missing]
            L += [""]
        else:
            L += ["Forecast origin: " + (o[0] if len(o) == 1 else ", ".join(o)
                                         + "  (the series do NOT share one origin)")
                  + (f" {self.edition}" if self.edition and len(o) == 1 else "")]
            if self.edition:
                k = sum(bool(e.flag) for c in self.chapters for e in c.entries)
                L += [f"PROVISIONAL EDITION: the last figure of {k} series is not "
                      f"final (a letter next to its date: {_flags()}). The "
                      "definitive edition follows with the final figure; the "
                      f"last one is that of {self.definitive}."]
            L += [""]
        s = self.signals(band)
        L += [f"SIGNALS: {len(s)} last datum beyond {band:g} SD" if len(s) == 1
              else f"SIGNALS: {len(s)} last data beyond {band:g} SD"]
        L += [f"  {ch}: {name} ({z:+.1f} SD)" for ch, name, z in s] + [""]
        a = self.advances()
        if a:
            k = sum(abs(z) > band for *_, z in a)
            L += [f"ADVANCE FIGURES: {len(a)} not final, each against the forecast "
                  f"one step before it; {k} beyond {band:g} SD"]
            L += [f"  {ch}: {name}, {d} {f} ({z:+.1f} SD)"
                  + (" *" if abs(z) > band else "") for ch, name, d, f, z in a] + [""]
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


    def html(self, band: float = BAND, folder: str = "") -> str:
        """The same bulletin as one page of HTML (see `page.bulletin`)."""
        return _page.bulletin(self, band, folder)

    def write_html(self, folder: str, band: float = BAND,
                   name: str = "") -> tuple[str, str]:
        """Write the bulletin and the page of keys in `folder`; their paths."""
        return _page.write(self, folder, band, name)


def _flags() -> str:
    from .tracking import FLAGS
    return ", ".join(f"{f}, {s}" for f, s in FLAGS.items())


_KEYS = {"out", "series", "title", "unit", "source", "comments", "page", "model",
         "data", "case"}


def _raw(path: str) -> tuple[dict, str]:
    with open(path, "rb") as fh:
        try:
            raw = _toml.load(fh)
        except _toml.TOMLDecodeError as e:
            raise ValueError(f"{path}: not a registry ({e})") from None
    return raw, os.path.dirname(os.path.abspath(path))


def _plan(path: str, here: str, work: str, s: dict, provisional: str = "track"):
    if ("model" in s) != ("data" in s):
        raise ValueError(f"{path}: `model` and `data` go together (the series "
                         f"of {s.get('model') or s.get('data')})")
    if "out" in s:
        raise ValueError(f"{path}: a series with `model` and `data` has no `out`: "
                         "the cycle writes it")
    return _cycle.plan(os.path.join(here, str(s["model"])),
                       os.path.join(here, str(s["data"])), work, provisional)


def registry_plans(path: str) -> tuple[list, str]:
    """What the cycle has to forecast (a `cycle.Plan` per series that declares
    `model` and `data`), and the folder of the pages."""
    raw, here = _raw(path)
    work = os.path.join(here, str(raw.get("work", _cycle.WORK)))
    return ([_plan(path, here, work, s, str(raw.get("provisional", "track")))
             for c in raw.get("chapter", [])
             for s in c.get("series", []) if "model" in s or "data" in s],
            os.path.join(here, str(raw.get("site", _cycle.SITE))))


def read_service(path: str) -> Service:
    """A service from its registry, with the FORECAST REPORT of every series."""
    raw, here = _raw(path)
    svc = Service(str(raw.get("name", "")) or os.path.basename(path), path=path)
    svc.work_root = os.path.join(here, str(raw.get("work", _cycle.WORK)))
    if raw.get("archive"):
        svc.archive_root = os.path.join(here, str(raw["archive"]))
    for c in raw.get("chapter", []):
        ch = Chapter(str(c.get("title", "")))
        for s in c.get("series", []):
            if set(s) - _KEYS:
                raise ValueError(f"{path}: {sorted(set(s) - _KEYS)} is not a key of "
                                 f"a series (they are {sorted(_KEYS)})")
            if "model" in s or "data" in s:
                p = _plan(path, here, svc.work_root, s,
                          str(raw.get("provisional", "track")))
                if not os.path.exists(p.out):
                    raise ValueError(f"{path}: {p.model.series} has no forecast "
                                     f"from {p.origin} yet: run the cycle")
                s = dict(s, out=p.out, series=s.get("series", p.model.series))
                if "page" not in s and os.path.exists(p.page):
                    s["page"] = p.page
                if p.track and not os.path.exists(p.advance_out):
                    raise ValueError(f"{path}: {p.model.series} has advance "
                                     f"figures after {p.origin}, not tracked "
                                     "yet: run the cycle")
            else:
                p = None
            if "out" not in s:
                raise ValueError(f"{path}: a series of {ch.title!r} without its `out`")
            if "case" in s and not os.path.isfile(os.path.join(here, str(s["case"]))):
                raise ValueError(f"{path}: the case {s['case']} does not exist: "
                                 "write it, or take the key away")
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
            if p is not None and p.track:
                e.advance_report = next(
                    (r for r in read_reports(p.advance_out) if r.series == e.series),
                    None)
                if e.advance_report is None:
                    raise ValueError(f"{path}: no FORECAST REPORT of {e.series!r} "
                                     f"in {p.advance_out}")
                e.advance = advances(e.advance_report, p.left_out,
                                     track(e.report).sd)
                if os.path.exists(p.advance_page):
                    e.advance_page = p.advance_page
            ch.entries.append(e)
        if not ch.entries:
            raise ValueError(f"{path}: the chapter {ch.title!r} has no series")
        svc.chapters.append(ch)
    if not svc.chapters:
        raise ValueError(f"{path}: a registry with no chapter")
    where: dict[str, Entry] = {}
    for c in svc.chapters:                  # a name is a folder of the archive
        for e in c.entries:                 # (the same report twice is one)
            if e.series in where and where[e.series].report.text != e.report.text:
                raise ValueError(
                    f"{path}: two series are called {e.series} ({where[e.series].name!r} "
                    f"and {e.name!r}). The name is the one written in the file "
                    "of each model (or in its `.out`): give each its own, as "
                    f"{e.series}_HSM for a shadow model")
            where.setdefault(e.series, e)
    return svc
