"""The rolling-origin evaluations the engines write, in one shape.

An evaluation is a set of rows (series, origin, horizon, actual, forecast)
from ONE model: estimated once on a window, its parameters held, the origin
rolled forward. Three files carry it:

* drtran `-C FILE` (C and port):   origin,horizon,actual,forecast,error
* drvec `<base>.recursive` (C and port): origin,h,series,actual,forecast,error
* fuf, origin by origin (`cycle.evaluate`, tool `evaluate_univariate`): the
  shape of drvec, under a first line `# fuf, rolling origin: ...`
* drvarma `NAME.recursive` (C and port): text, `origin series horizon level`,
  the forecast only: the actual values are taken from another evaluation of
  the same series (`compare` does it) or given by the caller (`with_actuals`).

The ORIGIN is an observation number, counted from 1, in all three. drtran and
drvec write it so. drvarma writes a date, and its header says where the first
one falls (`estwin=E`: the first origin is observation E, and they advance one
period at a time); the date is kept as the row's label.

janus does NOT read the engines' error column: it recomputes it, always as
OBSERVED minus FORECAST, which is fuf's convention. The three engines now write
it so too; drtran wrote forecast minus actual until its CSV took fuf's sign
(2026-12-20), and recomputing keeps its older files right.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Row:
    series: str
    origin: int          # observation number of the last datum used, from 1
    horizon: int
    actual: float | None
    forecast: float
    label: str = ""      # the origin as the file writes it, when it is a date

    @property
    def error(self) -> float | None:
        """Observed minus forecast (fuf)."""
        return None if self.actual is None else self.actual - self.forecast


@dataclass
class Evaluation:
    rows: list[Row] = field(default_factory=list)
    source: str = ""     # "drtran" | "drvec" | "drvarma" | "fuf"
    path: str = ""

    @property
    def series(self) -> list[str]:
        out: list[str] = []
        for r in self.rows:
            if r.series not in out:
                out.append(r.series)
        return out

    def of(self, series: str) -> list[Row]:
        return [r for r in self.rows if r.series == series]

    def with_actuals(self, series: str, values: list[float]) -> "Evaluation":
        """The same evaluation with the outcomes of `series` taken from its
        data: `values[t - 1]` is observation t, in the units of the forecasts.
        A forecast of an observation the data do not reach keeps no outcome.
        """
        rows = []
        for r in self.rows:
            t = r.origin + r.horizon
            if r.series == series:
                r = Row(r.series, r.origin, r.horizon,
                        float(values[t - 1]) if 1 <= t <= len(values) else None,
                        r.forecast, r.label)
            rows.append(r)
        return Evaluation(rows, self.source, self.path)


def _num(x: str) -> float | None:
    try:
        return float(x)
    except ValueError:
        return None


def _origin(path: str, x: str) -> int:
    x = x.strip()
    if not x.isdigit():
        raise ValueError(f"{path}: origin {x!r} is not an observation number")
    return int(x)


def read_evaluation(path: str, series: str = "") -> Evaluation:
    """Read an engine's evaluation file, whichever engine wrote it.

    `series` names the series of a drtran CSV, which carries one series and
    does not name it.
    """
    with open(path, encoding="utf-8", errors="replace") as fh:
        lines = fh.read().splitlines()
    head = next((l for l in lines if l and not l.startswith("#")), "")
    ev = Evaluation(path=path)
    if head.replace(" ", "") == "origin,horizon,actual,forecast,error":
        ev.source = "drtran"
        for l in lines:
            t = l.split(",")
            if len(t) == 5 and _num(t[2]) is not None and t[1].strip().isdigit():
                ev.rows.append(Row(series or "Y", _origin(path, t[0]), int(t[1]),
                                   float(t[2]), float(t[3])))
    elif head.replace(" ", "") == "origin,h,series,actual,forecast,error":
        ev.source = "fuf" if lines[0].startswith("# fuf") else "drvec"
        for l in lines:
            t = l.split(",")
            if len(t) == 6 and t[1].strip().isdigit() and _num(t[3]) is not None:
                ev.rows.append(Row(t[2].strip(), _origin(path, t[0]), int(t[1]),
                                   float(t[3]), float(t[4])))
    elif any(l.split() == ["origin", "series", "horizon", "level"] for l in lines[:6]):
        ev.source = "drvarma"
        m = next((re.search(r"estwin=(\d+)", l) for l in lines[:6]
                  if "estwin=" in l), None)
        if m is None:
            raise ValueError(f"{path}: no `estwin=E` in the header, so the "
                             "origins cannot be numbered")
        first, seen = int(m.group(1)), {}
        for l in lines:
            t = l.split()
            if len(t) == 4 and t[2].isdigit() and _num(t[3]) is not None:
                o = seen.setdefault(t[0], first + len(seen))
                ev.rows.append(Row(t[1], o, int(t[2]), None, float(t[3]), t[0]))
    else:
        raise ValueError(f"{path}: not an evaluation file janus knows "
                         "(drtran -C, drvec .recursive, drvarma .recursive)")
    if not ev.rows:
        raise ValueError(f"{path}: no rows")
    return ev


def read_values(path: str) -> list[float]:
    """The data of a series from a text file, one observation per line, in
    order: the LAST field of each line that is a number (so a column of
    numbers and a `date,value` CSV both read; a heading is skipped)."""
    out = []
    with open(path, encoding="utf-8", errors="replace") as fh:
        for l in fh:
            t = l.replace(",", " ").replace(";", " ").split()
            if t and _num(t[-1]) is not None:
                out.append(float(t[-1]))
    if not out:
        raise ValueError(f"{path}: no numbers in it")
    return out
