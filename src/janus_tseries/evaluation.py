"""The rolling-origin evaluations the engines write, in one shape.

An evaluation is a set of rows (series, origin, horizon, actual, forecast)
from ONE model: estimated once on a window, its parameters held, the origin
rolled forward. Three files carry it:

* drtran `-C FILE` (C and port):   origin,horizon,actual,forecast,error
* drvec `<base>.recursive` (C and port): origin,h,series,actual,forecast,error
* drvarma `NAME.recursive` (C and port): text, `origin series horizon level`,
  the forecast only: the actual values are taken from another evaluation of
  the same series or given by the caller.

janus does NOT read the engines' error column. drtran writes forecast minus
actual and the other two actual minus forecast; janus recomputes it, always
as OBSERVED minus FORECAST, which is fuf's convention.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Row:
    series: str
    origin: str          # as the file writes it: an observation number or a date
    horizon: int
    actual: float | None
    forecast: float

    @property
    def error(self) -> float | None:
        """Observed minus forecast (fuf)."""
        return None if self.actual is None else self.actual - self.forecast


@dataclass
class Evaluation:
    rows: list[Row] = field(default_factory=list)
    source: str = ""     # "drtran" | "drvec" | "drvarma"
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


def _num(x: str) -> float | None:
    try:
        return float(x)
    except ValueError:
        return None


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
                ev.rows.append(Row(series or "Y", t[0].strip(), int(t[1]),
                                   float(t[2]), float(t[3])))
    elif head.replace(" ", "") == "origin,h,series,actual,forecast,error":
        ev.source = "drvec"
        for l in lines:
            t = l.split(",")
            if len(t) == 6 and t[1].strip().isdigit() and _num(t[3]) is not None:
                ev.rows.append(Row(t[2].strip(), t[0].strip(), int(t[1]),
                                   float(t[3]), float(t[4])))
    elif any(l.split() == ["origin", "series", "horizon", "level"] for l in lines[:6]):
        ev.source = "drvarma"
        for l in lines:
            t = l.split()
            if len(t) == 4 and t[2].isdigit() and _num(t[3]) is not None:
                ev.rows.append(Row(t[1], t[0], int(t[2]), None, float(t[3])))
    else:
        raise ValueError(f"{path}: not an evaluation file janus knows "
                         "(drtran -C, drvec .recursive, drvarma .recursive)")
    if not ev.rows:
        raise ValueError(f"{path}: no rows")
    return ev
