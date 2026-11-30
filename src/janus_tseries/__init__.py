"""janus — forecasting and tracking across the ATSW suite.

Two faces, one origin. Looking forward, the forecast; looking back, the
tracking of what was forecast against what happened. janus computes no
forecast: the engines do (fuf, drtran, drvarma, drvec, in C or in their Python
ports) and janus reads what they write, puts it in one convention, compares
and reports.

The convention is fuf's: the error is OBSERVED minus FORECAST.
"""
from .compare import Comparison, Horizon, NotComparable, compare, diebold_mariano
from .evaluation import Evaluation, Row, read_evaluation
from .report import ForecastReport, Line, read_reports
from .tracking import Datum, Track, Tracking, track, tracking
from .service import Chapter, Entry, Service, read_service
from .summary import Summary, SummaryRow, YearEnd, p_plus, summary, summary_row

__version__ = "0.0.1"
__all__ = ["Comparison", "Horizon", "NotComparable", "compare", "diebold_mariano",
           "Evaluation", "Row", "read_evaluation",
           "ForecastReport", "Line", "read_reports",
           "Summary", "SummaryRow", "YearEnd", "p_plus", "summary", "summary_row",
           "Datum", "Track", "Tracking", "track", "tracking",
           "Chapter", "Entry", "Service", "read_service",
           "__version__"]
