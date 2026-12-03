"""The summary table of a chapter of the service, one line per series.

Treadway's design (J. of Forecasting 13, 1994, figure 2): for each series,
the variation over one year at the last observed end of year and at the next
two, the forecasts with their standard deviation in brackets, and P+: the
probability that this year's value comes out above last year's,

    P+ = Phi((forecast at this end of year - observed at the last one) / SD),

in per cent and never written above 99. Everything is read from fuf's
FORECAST REPORT; janus computes no forecast.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from .report import ForecastReport, Line

#: P+ is never written as a certainty. The article writes 99 where the normal
#: gives more; the floor at 1 is its mirror (the article shows none that low).
P_MAX, P_MIN = 99, 1


def p_plus(forecast: float, last: float, sd: float) -> int:
    """P+ in per cent: Phi((forecast - last) / sd), kept within 1..99."""
    if not sd > 0:
        raise ValueError(f"P+ needs a positive standard deviation, not {sd}")
    p = 50.0 * (1.0 + math.erf((forecast - last) / sd / math.sqrt(2.0)))
    return min(P_MAX, max(P_MIN, round(p)))


def _period_year(date: str) -> tuple[int, int]:
    """("12/2023") -> (12, 2023); an annual date ("1911") -> (1, 1911)."""
    if "/" in date:
        p, y = date.split("/")
        return int(p), int(y)
    return 1, int(date)


def frequency(rep: ForecastReport) -> int:
    """Observations per year, from the dates of the table: 1, 4 or 12."""
    if "/" not in rep.lines[0].date:
        return 1
    return 12 if max(_period_year(l.date)[0] for l in rep.lines) > 4 else 4


@dataclass(frozen=True)
class YearEnd:
    year: int
    value: float                # the variation over one year at the end of year
    sd: float | None            # None: observed


@dataclass
class SummaryRow:
    series: str
    origin: str
    last: YearEnd | None        # the last observed end of year
    ahead: list[YearEnd]        # the next two at most, forecasts
    p_plus: int | None
    title: str = ""
    comments: str = ""
    flag: str = ""              # of its origin, when that figure is not final


def _year_end(l: Line, freq: int) -> YearEnd | None:
    period, year = _period_year(l.date)
    if freq > 1 and period != freq:
        return None
    # with annual data the variation over one period IS the one over one year
    value, sd = (l.period, l.period_sd) if freq == 1 else (l.annual, l.annual_sd)
    return None if value is None else YearEnd(year, value, sd)


def summary_row(rep: ForecastReport, title: str = "", comments: str = "",
                freq: int = 0) -> SummaryRow:
    """The line of one series, from its FORECAST REPORT.

    freq: observations per year; read from the dates when 0.
    """
    freq = freq or frequency(rep)
    ends = [e for e in (_year_end(l, freq) for l in rep.lines) if e]
    seen = [e for e in ends if e.sd is None]
    ahead = [e for e in ends if e.sd is not None][:2]
    last = seen[-1] if seen else None
    p = None
    if last and ahead and ahead[0].year == last.year + 1 and ahead[0].sd > 0:
        p = p_plus(ahead[0].value, last.value, ahead[0].sd)
    return SummaryRow(rep.series, rep.origin, last, ahead, p, title, comments)


@dataclass
class Summary:
    chapter: str
    rows: list[SummaryRow] = field(default_factory=list)

    def table(self) -> str:
        """The table as text: one line per series, the years as columns."""
        years = sorted({e.year for r in self.rows
                        for e in ([r.last] if r.last else []) + r.ahead})
        name = max([len("SERIES")] + [len(r.title or r.series) for r in self.rows])

        def cell(r: SummaryRow, y: int) -> str:
            for e in ([r.last] if r.last else []) + r.ahead:
                if e.year == y:
                    return (f"{e.value:8.2f}" + (f" ({e.sd:.2f})" if e.sd is not None
                                                 else "")).ljust(17)
            return f"{'-':>8}".ljust(17)
        head = (f"{'SERIES':<{name}}  {'ORIGIN':>8}  "
                + "".join(f"{y:>8}".ljust(17) for y in years) + f"{'P+':>3}  COMMENTS")
        L = [f"SUMMARY: {self.chapter}" if self.chapter else "SUMMARY",
             "Variation over one year at each end of year; forecasts with their "
             "standard deviation in brackets.",
             "P+: probability (%) that the first forecast end of year comes out "
             "above the last observed one.", "", head, "-" * len(head)]
        for r in self.rows:
            p = f"{r.p_plus:>3}" if r.p_plus is not None else f"{'-':>3}"
            L.append((f"{r.title or r.series:<{name}}  {r.origin.strip() + r.flag:>8}  "
                      + "".join(cell(r, y) for y in years) + f"{p}  {r.comments}").rstrip())
        return "\n".join(L)


def summary(reports: list[ForecastReport], chapter: str = "",
            titles: dict[str, str] | None = None,
            comments: dict[str, str] | None = None) -> Summary:
    """The summary table of a chapter: one line per FORECAST REPORT.

    titles, comments: by the name of the series in its report.
    """
    titles, comments = titles or {}, comments or {}
    return Summary(chapter, [summary_row(r, titles.get(r.series, ""),
                                         comments.get(r.series, ""))
                             for r in reports])
