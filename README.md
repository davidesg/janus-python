# janus

Forecasting and tracking across the ATSW suite. Two faces, one origin:
looking forward, the forecast; looking back, what was forecast against what
happened.

janus computes no forecast. The engines do (fuf, drtran, drvarma, drvec, in C
or in their Python ports) and janus reads what they write, puts it in one
convention (fuf's: the error is observed minus forecast), compares and
reports.

## Install

```
pip install janus-tseries            # the library
pip install "janus-tseries[mcp]"     # and the MCP server, `janus`
pip install "janus-tseries[sheets]"  # and the sheets of a case, drawn in Python
```

It is part of the ATSW suite: `pip install atsw` brings it with the engines
and the other assistants (art, mtram, sima). From a checkout, `pip install
".[mcp]"`.

Python 3.10 or later; no dependency but the standard library (`tomli` on
3.10). The MCP server is registered like any other (`claude mcp add janus
janus`).

## What it reads

| File | Written by | Read with |
|---|---|---|
| the `.out` with its `FORECAST REPORT` | fuf; drtran, drvarma and drvec with a forecast (`-f H`, `-forecast H`), from any origin (`-O g`) | `read_reports` |
| the rolling-origin evaluation | drtran `-estwin E -f H -C FILE`; drvarma and drvec `-estwin E` (their `.recursive`) | `read_evaluation` |
| the data of a series, one value per line | anyone | `read_values` |
| the registry of a service (TOML) | the analyst | `read_service` |

The files of the Python ports (fuf-py, drtran-py, drvarma, drvec-py) are read
like those of the C programs.

## One example, whole

Two models of one series, the Spanish CPI, estimated on its first 216
observations and rolled forward with the parameters held: is the second
worth keeping over the first? (Here they are the same univariate model run by
two engines, so the answer is known; the files are in `tests/data/engines`.)

```
drtran  IPC_ES.pre IPC_FR.pre -0 -estwin 216 -f 24 -C uni.csv
drvarma IPC_ES.pre IPC_FR.pre IPC_DE.pre 0 0 -diagcov -forecast 24 -estwin 216 -o system
```

```python
from janus_tseries import compare, read_evaluation, read_values

a = read_evaluation("uni.csv", "IPC_ES")              # the yardstick
b = read_evaluation("system.recursive")               # drvarma writes no outcomes:
b = b.with_actuals("IPC_ES", read_values("IPC_ES.txt"))   # they come from the data
print(compare(a, b, "IPC_ES", labels=("drtran", "drvarma"), balanced=True).table())
```

```
IPC_ES: drvarma against drtran, the yardstick. 24 origins in common.

   h    n  n_eff   RMSE drtran  RMSE drvarma   ratio      DM       p  reading
   1   24   24.0      0.507140      0.507140   1.000       -       -  same
   2   24   12.0      0.796151      0.796151   1.000       -       -  same
  ...

No horizon tells drvarma from drtran (Diebold-Mariano at 0.05 and an RMSE at
least 2 % apart): drvarma is not justified by its forecasts and drtran stands.
```

Then the service. Each month the engine forecasts from the new origin with
the parameters of the estimation (`-estwin E -O -1`) and writes its `.out`;
the registry says which series make the service:

```toml
name = "A service of two chapters"

[[chapter]]
title = "Prices"

[[chapter.series]]
out      = "IPC_ES_FR.out"      # relative to this file
series   = "IPC_ES"             # when the .out carries several
title    = "CPI, Spain"
unit     = "2021 = 100"
source   = "INE"
comments = "S3/2020 -1.2"
```

```python
from janus_tseries import read_service
print(read_service("prices.toml").bulletin())
```

```
A service of two chapters
=========================
Forecast origin: 12/2021

SIGNALS: 1 last datum beyond 2 SD
  Prices: CPI, Spain (+4.4 SD)

TRACKING: Prices
ERR: observed minus forecast, one step ahead; SD: of that forecast. * marks a last datum beyond 2 SD.

SERIES          DATE       ERR        SD  ERR/SD     BEYOND 2 SD BEFORE IT
--------------------------------------------------------------------------
CPI, Spain   12/2021    1.1065    0.2503    4.42 *   2 of 6  9/2021 (+2.3)  10/2021 (+3.0)
...
SUMMARY: Prices
...
```

The bulletin answers "what has just happened?" before "what will happen?":
the signals first, then the tracking and the summary table of each chapter.
The ERR of an observed line is a true forecast error only when the parameters
come from before it (`-estwin E` with `-O g`); with the model estimated on
the whole sample it is a residual.

## The pieces

* `read_evaluation` reads the rolling-origin evaluation of any of the three
  engines (drtran `-C`, drvec `.recursive`, drvarma `.recursive`) into one
  shape, with the origin as an observation number. drvarma writes no outcomes:
  they come from the other evaluation, or from the data (`with_actuals`).
* `compare` gives, horizon by horizon, RMSE, MAE and bias of each, the ratio
  against the yardstick and Diebold-Mariano (quadratic loss, HAC to lag h - 1,
  the small-sample correction of Harvey, Leybourne and Newbold). It is
  `lib/fcomp` of the suite and gives its numbers. It refuses two evaluations
  scored against different data.
* The verdict is the rule of the suite: the larger model is kept over its
  yardstick if and only if it forecasts better out of sample. A difference
  counts at a horizon only when Diebold-Mariano is significant AND the RMSE
  are at least 2 % apart (`MATERIAL`): over many horizons some test passes on
  a ratio of 0.998, and that is two models that forecast the same. Levels are
  in the units of the files.
* `compare(..., balanced=True)` judges every horizon on the same origins
  (those that have all of them); `compare_several` and `table_several` put
  several models side by side against one yardstick; `read_values` reads the
  data of a series for `with_actuals`.

* `summary` builds the summary table of a chapter of the service (Treadway,
  J. of Forecasting 13, 1994, figure 2) from the FORECAST REPORT of each
  series: the variation over one year at the last observed end of year and at
  the next two, each forecast with its standard deviation, and P+, the
  probability that this year ends above the last one
  (`Phi((forecast - last observed) / SD)`, in per cent, within 1..99).

* `tracking` measures each datum against the standard deviation of its
  one-step forecast, from the ERR of the same table, and marks those beyond
  two standard deviations (the lines of fuf's graph of errors).
  Many of them together are not a signal but an episode the model does not
  know, or a change that has stayed: the table says so, and `track_history`
  shows it year by year from a rolling-origin evaluation (where it begins,
  whether it has closed). It calls for intervention analysis and a
  re-estimation, not for discarding the model.

* `read_service` reads the registry of a service, a TOML file with its
  chapters and, per series, the engine's `.out`, title, unit, source and
  comments, and `Service.bulletin()` writes the bulletin of the origin: the
  signals first, then the tracking and the summary of each chapter.

* `Service.archive()` puts the forecasts on record: the FORECAST REPORT of
  each series as `ARCHIVE/SERIES/YYYY-PP.out`, as the engine wrote it. No
  report on record is rewritten: one of an origin already kept that comes out
  different is refused. It is called whenever a figure arrives.
  `Service.at("5/2026")` puts the bulletin of a period together from the
  archive: partial, and saying which series are still to come, until the last
  one arrives; then `archive()` keeps it, once.
  `read_archive(...).record(series)` reads the record back: every archived
  forecast against the datum that came later (the observed line of a later
  report), by horizon: bias, RMSE against the standard deviation the model
  announced, and the errors beyond the band against those it announces.
  By chapter and for the whole service (`Service.record`) the series are
  pooled, each error over the standard deviation its forecast announced.

**The cycle.** `janus-cycle service.toml` (tool `run_cycle`) does, each time
a figure arrives, all of the above in one call. A series of the registry
then declares, instead of `out`,

    model = "models/forecast_IPC_ES.inp"   # fuf's input, as `fue IPC_ES -f 24`
                                           # wrote it on the estimation window
    data  = "data/IPC_ES.csv"              # the series to date (date,value)

and fuf (1.10 or later; `--fuf`, `$JANUS_FUF` or the PATH) forecasts from the
last datum with the parameters of that file, in `work/YYYY-PP/`: its `.out`,
which janus reads, and its page in PDF, which the bulletin links to. The
reports go on record and the pages are written in `site/`. Nothing is
re-estimated: a new model file is the analyst's decision. If the CSV has a
column `flag`, the last data that are not final (`e` estimated, `p`
provisional) are advance figures, and the service has two editions. The
definitive one is that of the last final figure (`site/YYYY-PP.html`), with
each advance figure tracked against its forecast. The provisional one is
the service speaking when the advance arrives: fuf is run once more with
it, in `work/YYYY-PP/advance/`, and the bulletin of that run, with the flag
next to every date that is not final, is `site/index.html` and
`site/YYYY-PP.e.html`. When the final figure comes the definitive edition
of that period is made; the provisional one stays as issued. Both are kept
(`SERIES/advance/YYYY-PP.e.out`, `bulletins/YYYY-PP.e.txt`), and the record
of the service is made of the definitive ones only.
`provisional = "skip"` at the top of the registry leaves the advance
figures out altogether, and `"use"` takes them as data like the others.

The MCP server (`janus`, with the extra `janus-tseries[mcp]`) has seventeen tools:
`compare_forecasts`, `compare_models`, `forecast_report`, which reads back
the FORECAST REPORT of any engine's `.out`, `summary_table`,
`tracking_table`, `tracking_history`, `service_bulletin`, `bulletin_page`,
`evaluate_univariate`, `run_cycle`, `archive_service`
`service_record`, and for the written case of a series `case_protocol`,
`case_dossier`, `model_sheets`, `case_check` and `case_page`.

**The case of a series.** Behind each model of a service there is its
analysis, written up. The guion the analysis kept is the exhaustive record;
the case is written from it by the assistant that made the analysis: the
models that embody a decision, each with a name (`EAH.3`), and the argument
from one to the next. janus gives the protocol (`case_protocol`), the
dossier of the guion (`case_dossier`), the sheet of each named model as fue
draws it from its `.pre` (`model_sheets`; `$JANUS_FUE` or the PATH), and a
check of the draft (`case_check`). It writes none of the prose. A case
lives next to its guion (`models/SERIES/case/SERIES.md`, sheets in
`case/sheets/`); a series of the registry that declares `case = "..."` has
its page written in `site/cases/` by the cycle, and the bulletin links to it
(`case_page` writes one page alone).

The bulletin is also a page of HTML (`Service.html`, `Service.write_html`,
tool `bulletin_page`): one file that stands alone, signals first, then each
chapter with its tracking and its summary table (forecasts shaded), and each
series opening onto its FORECAST REPORT as the engine wrote it. Next to it,
`keys.html`: what each column means, for a reader who is not a specialist.

The page of each series is the engines' own (fuf's report); janus draws none.
The registry says where it is (`page = "pages/IPC_ES.png"`, a file relative
to the registry, or a URL) and the bulletin links to it.
