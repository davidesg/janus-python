"""The cycle of a service: what is done each time a figure arrives.

    new data -> forecast from the new origin, the parameters held
             -> the page of each series, the bulletin -> the archive

janus computes no forecast here either: fuf does. Each series of the
registry declares, instead of an `out`,

    model = "models/forecast_IPC_ES.inp"   # fuf's input, as `fue NAME -f H`
                                           # wrote it on the estimation window
    data  = "data/IPC_ES.csv"              # the series to date

The model file holds the parameters and the innovation variance of the
estimation window, with the data of that window. The cycle writes a copy of
it with the data to date, and fuf forecasts from the last datum: the
parameters are not touched, so the ERR after the window are errors of true
forecasts. Nothing is re-estimated here, ever: re-estimating is a decision
of the analyst, made by writing a new model file.

The work of each origin is kept apart, WORK/YYYY-PP/: fuf's input, its
`.out` (what janus reads) and its page (`.pdf`).
"""
from __future__ import annotations

import csv
import os
import re
import shutil
import subprocess
from dataclasses import dataclass, field

from .archive import _stem
from .tracking import BAND

#: the folders of a registry that declares none
WORK, SITE = "work", "site"

_NOBS = "starting date of time series"
_DATA = "** Time series"


@dataclass
class Model:
    """fuf's input file of a series: its heading, and its data apart."""
    path: str
    series: str
    freq: int
    period: int                 # of the first observation
    year: int
    values: list[float]
    lines: list[str] = field(default_factory=list, repr=False)
    _nobs: int = 0              # index of the line of the observations
    _data: int = 0              # index of the heading of the data

    def date(self, n: int) -> str:
        """The date of observation n (from 1), as fuf writes it."""
        k = self.period - 1 + n - 1
        return (str(self.year + n - 1) if self.freq == 1
                else f"{k % self.freq + 1}/{self.year + k // self.freq}")

    def to(self, values: list[float]) -> str:
        """The same file with these data: fuf's input from their last datum."""
        L = list(self.lines)
        L[self._nobs] = f" {len(values)}  {self.period} {self.year} {self.series}"
        return "\n".join(L[:self._data + 1] + [f"{v!r} " for v in values] + [""])


def read_model(path: str) -> Model:
    with open(path, encoding="utf-8", errors="replace") as fh:
        L = fh.read().split("\n")
    try:
        f = next(k for k, l in enumerate(L) if l.startswith("** Frequency"))
        i = next(k for k, l in enumerate(L) if _NOBS in l)
        j = next(k for k, l in enumerate(L) if l.startswith(_DATA))
        t = L[i + 1].split()
        freq, n, period, year, name = int(L[f + 1]), int(t[0]), int(t[1]), int(t[2]), t[3]
    except (StopIteration, ValueError, IndexError):
        raise ValueError(f"{path}: not an input file of fuf") from None
    if not any("Forecast horizon" in l for l in L[i:j]):
        raise ValueError(f"{path}: an input file of fue, not of fuf (no forecast "
                         "horizon): `fue NAME -f H` writes the one of fuf")
    rows = [l.split() for l in L[j + 1:] if l.strip()]
    if any(len(r) != 1 for r in rows):
        raise ValueError(f"{path}: its data have more than one column (a "
                         "deterministic variable of its own): the cycle cannot "
                         "extend it")
    try:
        values = [float(r[0]) for r in rows]
    except ValueError:
        raise ValueError(f"{path}: data that are not numbers") from None
    if len(values) != n:
        raise ValueError(f"{path}: {n} observations declared, {len(values)} written")
    return Model(path, name, freq, period, year, values, L, i + 1, j)


#: flags of a datum that is not the final figure (Eurostat: estimated,
#: provisional)
PROVISIONAL = ("e", "p")


def read_data(path: str) -> tuple[list[float], list[str], list[str]]:
    """The series to date: (values, dates, flags). A column of numbers, or a
    CSV with a column `value`, optionally one `flag` (the status of each
    datum) and, to be checked against the model, one `date`
    ("2026-05", "2026-5", "2026"). With dates, the data may begin before the
    model does: they are taken from its first date on."""
    with open(path, encoding="utf-8", newline="") as fh:
        rows = [r for r in csv.reader(fh) if r and "".join(r).strip()]
    if not rows:
        raise ValueError(f"{path}: no data")
    head = [c.strip().lower() for c in rows[0]]
    try:
        if "value" in head:
            v, d = head.index("value"), head.index("date") if "date" in head else None
            f = head.index("flag") if "flag" in head else None
            return ([float(r[v]) for r in rows[1:]],
                    [r[d].strip() for r in rows[1:]] if d is not None else [],
                    [r[f].strip().lower() if f < len(r) else "" for r in rows[1:]]
                    if f is not None else [])
        if any(len(r) != 1 for r in rows):
            raise ValueError(f"{path}: several columns and none called `value`")
        return [float(r[0]) for r in rows], [], []
    except (ValueError, IndexError) as e:
        raise ValueError(f"{path}: not the data of a series ({e})") from None


def _as_fuf(date: str, freq: int) -> str:
    """"2026-05" -> "5/2026"; "2026" -> "2026"."""
    t = date.replace("/", "-").split("-")
    if freq == 1:
        return str(int(t[0]))
    return f"{int(t[1])}/{int(t[0])}"


@dataclass
class Plan:
    """What the cycle does with one series."""
    model: Model
    values: list[float]
    origin: str                 # date of the last datum
    folder: str                 # WORK/YYYY-PP
    revised: int = 0            # data of the estimation window that changed
    change: float = 0.0         # the largest change
    left_out: list[tuple[str, str]] = field(default_factory=list)
                                # (date, flag) of the last data, not final

    @property
    def stem(self) -> str:
        return os.path.splitext(os.path.basename(self.model.path))[0]

    @property
    def out(self) -> str:
        return os.path.join(self.folder, self.stem + ".out")

    @property
    def page(self) -> str:
        return os.path.join(self.folder, self.stem + ".pdf")


def plan(model: str, data: str, work: str, provisional: str = "skip") -> Plan:
    """Where the forecast of a series from its last datum goes, and from what.

    provisional: "skip" leaves out the last data that are not final (flag
    `e` or `p`): the origin is the last final figure, so the forecast of an
    origin is made once, with the datum that stays. "use" takes them.
    """
    if provisional not in ("skip", "use"):
        raise ValueError(f"provisional = {provisional!r}: it is \"skip\" or \"use\"")
    m = read_model(model)
    values, dates, flags = read_data(data)
    out = []
    while provisional == "skip" and flags and flags[-1] in PROVISIONAL:
        out.insert(0, (len(values), flags.pop()))
        values, dates = values[:-1], dates[:-1]
    E = len(m.values)
    if dates:
        try:
            first = _as_fuf(dates[0], m.freq)
        except (ValueError, IndexError):
            raise ValueError(f"{data}: {dates[0]!r} is not a date") from None
        if first != m.date(1):                  # a longer history: from the
            try:                                # first datum of the model on
                k = [_as_fuf(d, m.freq) for d in dates].index(m.date(1))
            except (ValueError, IndexError):
                raise ValueError(f"{data}: begins at {first} and has no {m.date(1)}"
                                 f", where the model of {m.series} begins") from None
            values = values[k:]
            out = [(n - k, f) for n, f in out]
    if len(values) < E:
        raise ValueError(f"{data}: {len(values)} data from {m.date(1)}, fewer than "
                         f"the {E} of the estimation window of {model}")
    gaps = [abs(a - b) for a, b in zip(m.values, values)]
    tol = [1e-9 * max(1.0, abs(a)) for a in m.values]
    origin = m.date(len(values))
    return Plan(m, values, origin, os.path.join(work, _stem(origin)),
                sum(g > t for g, t in zip(gaps, tol)), max(gaps),
                [(m.date(n), f) for n, f in out])


def find_fuf(fuf: str = "") -> str:
    """The program fuf: the one given, $JANUS_FUF, or the one in the PATH."""
    cand = fuf or os.environ.get("JANUS_FUF", "") or "fuf"
    found = shutil.which(cand)
    if not found:
        raise ValueError(f"fuf not found ({cand}): give its path, or set JANUS_FUF")
    v = fuf_version(found)
    if v < FUF_MIN:
        raise ValueError(f"{found} is fuf {v[0]}.{v[1]:02d}: the cycle needs "
                         f"{FUF_MIN[0]}.{FUF_MIN[1]:02d} or later (give its path, "
                         "or set JANUS_FUF)")
    return found


#: the first fuf that writes the table janus reads
FUF_MIN = (1, 10)


def fuf_version(fuf: str) -> tuple[int, int]:
    """(1, 10) from the banner "FUF 1.10: ..." of the program."""
    try:
        r = subprocess.run([fuf], capture_output=True, text=True, errors="replace",
                           timeout=30)
        m = re.search(r"FUF (\d+)\.(\d+)", r.stdout + r.stderr)
    except (OSError, subprocess.TimeoutExpired):
        m = None
    if not m:
        raise ValueError(f"{fuf}: not the program fuf")
    return int(m.group(1)), int(m.group(2))


def forecast(p: Plan, fuf: str) -> None:
    """Write fuf's input with the data to date in the folder of its origin,
    and run fuf there."""
    os.makedirs(p.folder, exist_ok=True)
    with open(os.path.join(p.folder, p.stem + ".inp"), "w", encoding="utf-8") as fh:
        fh.write(p.model.to(p.values))
    for old in (p.out, p.page):                 # never read a forecast of before
        if os.path.exists(old):
            os.remove(old)
    r = subprocess.run([fuf, p.stem], cwd=p.folder, capture_output=True, text=True,
                       errors="replace")
    with open(os.path.join(p.folder, p.stem + ".log"), "w", encoding="utf-8") as fh:
        fh.write(r.stdout + r.stderr)
    if r.returncode != 0 or not os.path.exists(p.out):
        last = (r.stdout + r.stderr).strip().splitlines()[-1:] or [""]
        raise ValueError(f"{p.model.series}: fuf ended with {r.returncode} "
                         f"({last[0].strip()})")


def evaluate(model: str, data: str, out: str, fuf: str = "",
             provisional: str = "skip") -> tuple[str, int, int, int]:
    """The rolling-origin evaluation of a univariate model, by fuf.

    The model file holds the parameters of its estimation window (E data).
    fuf forecasts from every origin E, E + 1, ... up to the datum before the
    last, the parameters held, and each forecast is set against the datum
    that came. Written to `out` as

        # fuf, rolling origin: SERIES, estwin=E
        origin,h,series,actual,forecast,error

    (origin: the observation number of the last datum used; error: observed
    minus forecast), which `read_evaluation` reads and `compare` sets against
    the evaluation of any other model of the series. The forecasts are those
    of fuf's table: four decimals. Returns (series, E, origins, rows).
    """
    import tempfile
    from .report import read_reports
    exe = find_fuf(fuf)
    with tempfile.TemporaryDirectory() as tmp:
        p = plan(model, data, tmp, provisional)
        m, values, E = p.model, p.values, len(p.model.values)
        if len(values) <= E:
            raise ValueError(f"{data}: no datum after the {E} of the estimation "
                             "window: nothing to evaluate")
        rows = []
        for g in range(E, len(values)):
            q = Plan(m, values[:g], m.date(g), tmp)
            forecast(q, exe)
            rep = next(r for r in read_reports(q.out) if r.series == m.series)
            if rep.origin.strip() != m.date(g):
                raise ValueError(f"{m.series}: fuf forecast from {rep.origin.strip()}"
                                 f", not from {m.date(g)}")
            for h, l in enumerate(rep.forecasts, 1):
                if g + h <= len(values):
                    a = values[g + h - 1]
                    rows.append(f"{g},{h},{m.series},{a!r},{l.level!r},"
                                f"{a - l.level:.6g}")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(f"# fuf, rolling origin: {m.series}, estwin={E}\n"
                 "origin,h,series,actual,forecast,error\n" + "\n".join(rows) + "\n")
    return m.series, E, len(values) - E, len(rows)


@dataclass
class Cycle:
    """What a run of the cycle did."""
    plans: list[Plan] = field(default_factory=list)
    archived: object = None             # service.Archived, or None: no archive
    refused: str = ""                   # why nothing was archived
    pages: list[str] = field(default_factory=list)
    signals: list[tuple[str, str, float]] = field(default_factory=list)

    def report(self) -> str:
        L = [f"{len(self.plans)} series forecast by fuf, parameters held:"]
        for p in self.plans:
            n, E = len(p.values), len(p.model.values)
            L.append(f"  {p.model.series}: origin {p.origin}, {n - E} data after "
                     f"the {E} of its estimation window")
            for d, f in p.left_out:
                L.append(f"    {d} left out: not the final figure (flag {f})")
            if p.revised:
                L.append(f"    REVISED: {p.revised} of the {E} data its model was "
                         f"estimated with have changed (the largest by "
                         f"{p.change:.4g}); the parameters are those of before "
                         "the revision")
        if self.refused:
            L.append(f"NOT ARCHIVED: {self.refused}")
        elif self.archived is None:
            L.append("No archive: the registry names none (archive = \"FOLDER\").")
        else:
            new = sum(n for _, _, n in self.archived.series)
            L.append(f"Archive: {new} on record now, "
                     f"{len(self.archived.series) - new} already there.")
            L += [f"  Bulletin of {q}: {state}" for q, state in self.archived.bulletins]
        k = len(self.signals)
        L.append(f"Signals: {k}" + ("" if not k else ": " + ", ".join(
            f"{ch}: {name} ({z:+.1f} SD)" for ch, name, z in self.signals)))
        L += ["Pages:"] + [f"  {q}" for q in self.pages]
        return "\n".join(L)


def run(registry: str, fuf: str = "", band: float = BAND) -> Cycle:
    """One run of the cycle of the service of `registry`.

    For each series that declares `model` and `data`: fuf's forecast from the
    last datum, the parameters held. Then the archive (if the registry names
    one) and the pages: the bulletin of now (SITE/index.html), that of each
    period this run touched (SITE/YYYY-PP.html) and the keys. Call it
    whenever a figure arrives; it does again what is done, and the archive
    rewrites nothing.
    """
    from .service import read_service, registry_plans
    plans, site = registry_plans(registry)
    if not plans:
        raise ValueError(f"{registry}: no series declares `model` and `data`: "
                         "there is nothing for the cycle to forecast")
    exe = find_fuf(fuf)
    for p in plans:
        forecast(p, exe)
    svc = read_service(registry)
    c = Cycle(plans, signals=svc.signals(band))
    periods = sorted({p.origin for p in plans}, key=lambda d: _stem(d))
    if svc.archive_root:
        try:
            c.archived = svc.archive(band=band)
        except ValueError as e:
            c.refused = str(e)
    c.pages = list(svc.write_html(site, band))
    if c.archived is not None:
        for q in periods:
            c.pages.insert(1, svc.at(q).write_html(site, band)[0])
    return c


def main(argv: list[str] | None = None) -> int:
    import argparse
    ap = argparse.ArgumentParser(
        prog="janus-cycle", description="One run of the cycle of a service: "
        "forecast each series from its last datum with fuf (parameters held), "
        "archive, and write the bulletin.")
    ap.add_argument("registry", help="the TOML file of the service")
    ap.add_argument("--fuf", default="", help="the program fuf (default: "
                    "$JANUS_FUF, or the one in the PATH)")
    ap.add_argument("--band", type=float, default=BAND)
    a = ap.parse_args(argv)
    try:
        c = run(a.registry, a.fuf, a.band)
    except (OSError, ValueError) as e:
        print(f"janus-cycle: {e}")
        return 1
    print(c.report())
    return 2 if c.refused else 0


if __name__ == "__main__":
    raise SystemExit(main())
