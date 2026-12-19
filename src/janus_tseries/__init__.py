"""janus — forecasting and tracking across the ATSW suite.

Two faces, one origin. Looking forward, the forecast; looking back, the
tracking of what was forecast against what happened. janus computes no
forecast: the engines do (fuf, drtran, drvarma, drvec, in C or in their Python
ports) and janus reads what they write, puts it in one convention, compares
and reports.

The convention is fuf's: the error is OBSERVED minus FORECAST.
"""
from .archive import (Archive, HorizonRecord, Outcome, Pooled, Record, archive_reports,
                      keep_bulletin, read_archive)
from .compare import (MATERIAL, Comparison, Horizon, NotComparable, compare,
                      compare_several, diebold_mariano, table_several)
from .evaluation import Evaluation, Row, read_evaluation, read_values
from .report import ForecastReport, Line, read_reports
from .tracking import Datum, Track, Tracking, track, track_history, tracking
from .service import Archived, Chapter, Entry, Service, read_service
from .summary import Summary, SummaryRow, YearEnd, p_plus, summary, summary_row

__version__ = "0.2.1"
__all__ = ["Archive", "HorizonRecord", "Outcome", "Pooled", "Record", "archive_reports",
           "keep_bulletin", "read_archive",
           "MATERIAL", "Comparison", "Horizon", "NotComparable", "compare",
           "compare_several", "diebold_mariano", "table_several",
           "Evaluation", "Row", "read_evaluation", "read_values",
           "ForecastReport", "Line", "read_reports",
           "Summary", "SummaryRow", "YearEnd", "p_plus", "summary", "summary_row",
           "Datum", "Track", "Tracking", "track", "track_history", "tracking",
           "Archived", "Chapter", "Entry", "Service", "read_service",
           "__version__"]
