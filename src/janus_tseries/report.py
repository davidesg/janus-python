"""The FORECAST REPORT of fuf, as every engine of the suite writes it.

fuf, drtran, drvarma and drvec (C and ports) end their `.out` with the same
table, one per series: the last observations with their one-step error ERR
(observed minus forecast, in the scale of fuf), then the forecasts with their
standard deviations, in level and in variation over one period and over one
year. janus reads it; it computes none of it.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Line:
    date: str
    level: float
    level_sd: float | None
    period: float | None        # variation over one period
    period_sd: float | None
    annual: float | None        # variation over one year
    annual_sd: float | None
    err: float | None           # one-step error: only on observed lines

    @property
    def observed(self) -> bool:
        return self.level_sd is None


@dataclass
class ForecastReport:
    series: str
    origin: str                 # date of the last observation used
    lead: int
    lines: list[Line] = field(default_factory=list)
    path: str = ""
    text: str = ""              # the table as the engine wrote it

    @property
    def observed(self) -> list[Line]:
        return [l for l in self.lines if l.observed]

    @property
    def forecasts(self) -> list[Line]:
        return [l for l in self.lines if not l.observed]


def _cell(x: str) -> float | None:
    return None if x == "-" else float(x)


def read_reports(path: str) -> list[ForecastReport]:
    """Every FORECAST REPORT in an engine's `.out`, in the order written."""
    with open(path, encoding="utf-8", errors="replace") as fh:
        lines = fh.read().splitlines()
    out: list[ForecastReport] = []
    i = 0
    while i < len(lines):
        if not lines[i].startswith("FORECAST REPORT"):
            i += 1
            continue
        head = {}
        j = i + 1
        while j < len(lines) and not lines[j].lstrip().startswith("+--"):
            if ":" in lines[j]:
                k, v = lines[j].split(":", 1)
                head[k.strip()] = v.strip()
            j += 1
        try:
            rep = ForecastReport(head["VARIABLE NAME"], head["FORECAST ORIGIN"],
                                 int(head["LEAD TIME FOR FORECASTING"]), path=path)
        except (KeyError, ValueError) as e:
            raise ValueError(f"{path}, line {i + 1}: a FORECAST REPORT without "
                             f"its heading ({e})") from None
        rules = 0
        while j < len(lines) and rules < 3:          # two rules box the heading
            t = lines[j].split()
            if lines[j].lstrip().startswith("+--"):
                rules += 1
            elif rules == 2 and len(t) == 8:
                rep.lines.append(Line(t[0], float(t[1]), *map(_cell, t[2:])))
            j += 1
        if not rep.lines:
            raise ValueError(f"{path}, line {i + 1}: a FORECAST REPORT with no lines")
        rep.text = "\n".join(lines[i:j]).rstrip() + "\n"
        out.append(rep)
        i = j
    if not out:
        raise ValueError(f"{path}: no FORECAST REPORT in it")
    return out
