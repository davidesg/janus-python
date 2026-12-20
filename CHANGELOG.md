# Changelog — janus

## Unreleased

**drtran's evaluation has fuf's sign.** drtran (C and port) now writes the
`error` of its CSV as observed minus forecast, like drvarma, drvec and fuf.
janus never read that column (it recomputes the error), so no number changes;
the note in `evaluation.py` no longer says drtran writes it the other way.

**janus finds fuf-py (BUG-0003).** With no `fuf` given and no `$JANUS_FUF`,
`evaluate_univariate`, `run_cycle` and `janus-cycle` take the first of `fuf`
(the C) and `fuf-py` (the port pip installs with fue) that is fuf 1.10 or
later, in the PATH or beside this Python's scripts. In a plain `pip install
atsw` they answered "fuf not found".

**The server announces janus's version (BUG-0002).** `serverInfo.version` in
the `initialize` was the version of the `mcp` library (1.30.0).

Both found by the use test of atsw (art-python
docs/ESTUDIO-prueba-de-uso.md, findings 1 and 5).

## 0.2.1 — 2026-12-19

**janus works on Windows (BUG-0001).** The children it starts (fuf, fue,
pdftocairo) inherited the server's stdin, the client's pipe, and on Windows
they waited on it: `evaluate_univariate` and `run_cycle` answered "not the
program fuf". They now get no stdin, and what the sheets import (fue, pyfug,
matplotlib) is loaded when the server starts.

## 0.2.0 — 2026-12-18

**The references of the C, with the engines of the release** (PUBLISHING.md,
step 4). The runs of `tests/data/ports` repeated with fue 0.1.23, drvarma
0.4.0, drtran 0.2.8 and drvec 0.1.3 from PyPI: the FORECAST REPORT is the same
in all four (drvarma and drtran move only the last figure of some standard
errors in their parameter tables, which janus does not read). `lib/fcomp` of
atsw-gui main, linked again: `fcomp/fcomp_full_precision.txt` byte for byte
(every horizon there has n/h >= 5). The battery against those releases and
fue C 1.14: 115 passed.

The first version on PyPI (`janus-tseries`), and in the ATSW suite (`atsw`
2.2.0).

### On a par with the rest of the suite

The repository is on GitHub (`davidesg/janus-python`) with what the other
packages of the suite have: the battery on Linux, macOS and Windows
(`tests.yml`), publication by tag with a smoke test of the wheel in a clean
environment (`publish.yml`, `docs/PUBLISHING.md`), the tool reference
generated from the docstrings (`docs/TOOLS.md`, with a test that fails when
it is not them), a bug register (`bugs/`) and a test that nothing that ships
names a personal folder. The server is `janus_tseries.mcp_server.mcp`, as
art, mtram and sima name theirs, built when asked for: the library still
imports without the `mcp` package. New extra `sheets` (fue and pyfug, for
the sheets of a case drawn in Python).

### Version 2 of the protocol of the case

`case_protocol` gives version 2, the text David approved on 14 Dec 2026 after
the review of the 21 cases written with version 1. What changes for the
writer: the dossier is asked for after the last entry of the guion and the
case is written with it open; numbers come from the fields of the record;
the paragraph of the final diagnosis is compulsory and comes from the sheet;
one threshold (three standard deviations) for the residuals that are named;
the last sections depend on the purpose ("Forecasting" ending in what to
watch, "Handover to the system" ending in what reopens the case); a source
has three states (given by the analyst, found and not verified, verified by
whom and when); the grounds of an intervention govern how it is told; at
most three difficulties, from a longer closed list; the header carries the
version of the protocol.

`case_check` follows it: the header line "Protocol" and its version, at most
three difficulties, the section of the purpose, what reopens the case, "Q(33)"
(Q is written with its lag and its degrees of freedom), the three brackets
of a source, and the length: 2,000 words, 2,500 with two samples or two
final representations.

### The case is checked against its sheets and its guion

From the review of the 21 cases written with the protocol (14 Dec 2026): most
of their errors were sentences that the sheet of the model contradicts, and
figures taken from memory.

- `case_dossier` gives, under each model of the guion, what a reader will see
  in its sheet (`sheet:`), read from the text output of fue: the coefficients
  below twice their standard error, the intervention operators coefficient by
  coefficient, the residual mean with its standard error, every residual
  beyond three standard deviations with its date, the bars of the acf and of
  the pacf outside the bands, Q with its lag and degrees of freedom, the
  correlations of 0.7 or more. It says the date of the last entry of the
  guion. New module `sheetread`.
- `case_check`, with the folder of the sheets, reads what the draft says of
  its models (new module `casefacts`): the residuals beyond three standard
  deviations and the acf bars outside the bands of the final model and of the
  alternative that the prose does not name; "within the bands", "all ...
  significant" and "no evidence of misspecification" against the sheet; a Q,
  a residual with its date, and a coefficient with its standard error against
  the sheet.
- `case_check` finds the guion of the header line "Record" from the folder
  of the case upwards and reads it: the final model must be adopted there,
  the case must be later than its last entry, and every likelihood ratio
  quoted must be the statistic of a test on record or twice the difference
  of the likelihoods of two models of the record.
- `case_check` also reads: the difficulties against the closed list of the
  protocol installed, the closing ("The series": what the model implies for
  the forecasts, the defects that remain), the length with two marks (a note
  above 2,000 words, too long above 2,500; it was one mark at 2,300), and in
  an annual series the years are dates, not numbers of the argument.
- `compare_forecasts` says under its first line whether the table is
  balanced and, if it is not, that each ratio is of the n forecasts of its
  row and how many origins have every horizon.

What it finds is to be seen, not an error proved: a figure is attributed to
the last model named in its paragraph.

### The sheets can be drawn without the program fue

`model_sheets(..., engine="python")` (and `case.sheet`, `$JANUS_SHEETS`)
draws the sheet with fue-python and pyfug, the ports of fue C's equation
and page: the same page, with no binary, and the coefficients of the sheet
left as data next to it (NAME.json). The program fue stays the engine by
default; the ports are used on request, or when there is no program. Their
estimation is another run: same estimates and likelihood, and standard
errors that in models with weakly determined parameters are not those of
fue C. The difference with the record is in the line of each sheet.

**Fixed: two series of one name, and a model file that is not there.**
- A registry with two series of the same name (a shadow model whose file
  kept the name of the series of the service) made the cycle die with the
  raw error of the system, "[Errno 17] File exists", after archiving the
  first of the two. `read_service` now refuses it on reading, naming both,
  and `archive_reports` checks before anything is written.
- `evaluate_univariate` and the cycle, given a model file that does not
  exist, say what writes it (`fue NAME -f H` on the estimation window).

**The case of a series: what its written analysis is made from.**
- A service has a catalogue of models and, behind each, its analysis written
  up. Two layers: the guion (the exhaustive record, kept whole) and the case
  (the models that embody a decision and the argument between them). The
  assistant that made the analysis writes the case; janus writes no prose.
- `case.protocol()` and the tool `case_protocol`: how a case is written
  (drawn from how the theses of the school write theirs).
- `case.dossier(guion)` and `case_dossier`: every entry of a guion, as the
  writer needs it. Information criteria are left out.
- `case.sheet`, `case.sheets` and `model_sheets`: the page fue draws for
  each named model (residuals, acf and pacf, the equation with the standard
  error under each coefficient), from its `.pre`. The likelihood of the run
  must be that of the `.out` on record, or the sheet is refused.
- `case.html`, `case.write_page` and `case_page`: the case as a page, its
  header as a table of data, what is [MISSING] marked, the sheets folded at
  the end. A series of the registry declares `case = "FILE.md"`; the cycle
  writes its page in `site/cases/` and the bulletin links to it.
- The protocol is version 1 (4 Dec 2026), closed after a reading of two
  cases against the theses: the sheet rules (a paragraph accounts for what
  its sheet shows and never contradicts it); "influential" has the one
  meaning of the school, and a term kept for the bands of a forecasting
  model says so; a test is written as what is added, hypothesis, statistic,
  critical value, conclusion; no word of the workshop without what it is; a
  result is told once; the closing says what the model implies for the
  forecasts, and the section on forecasting ends with what to watch.
- `case.check` and `case_check`: what the form of a draft still lacks
  (first person, verbs of process, information criteria, names of tools,
  what is [MISSING], models without a sheet).

**Advance figures: a provisional edition next to the definitive one.**
- A last datum that is not final (flag `e` or `p` in the data: Eurostat's
  flash estimate) was left out by the cycle. Now the service speaks when it
  arrives, and again when the final figure does. fuf is run twice: from the
  last final figure (the definitive edition of that origin, as before) and
  with the advance figure after it (`work/YYYY-PP/advance/`).
- The provisional edition (`Service.provisional`) is the bulletin of the
  second run: forecasts from the advance figure, its flag next to every
  date that is not final. It is the page of now (`site/index.html`) and is
  kept under its own name (`site/YYYY-PP.e.html`,
  `ARCHIVE/bulletins/YYYY-PP.e.txt`, `ARCHIVE/SERIES/advance/YYYY-PP.e.out`;
  the first issued stays).
- The definitive edition shows each advance figure under its series, against
  the forecast one step before it. The record of the service is made of
  definitive editions only: nothing forecast from a figure that will change
  is judged as if it were final.
- `provisional = "track"` is the default of a registry now; "skip" (the
  default before) and "use" remain.

**Fixed: a verdict that rested on a degenerate test.**
- `diebold_mariano` gave statistics of 1e8 with p = 0 where the horizon came
  near the number of origins (the rectangular HAC variance with h - 1 lags is
  zero by identity there), and fell back to the iid variance, which ignores
  the overlap, when the HAC one was not positive. `compare` counted those
  horizons in its verdict (seen on a real case, 35 origins and 24 ahead).
  Now there is no test under 5 independent forecasts (n / h, `N_EFF_MIN`)
  nor with a HAC variance that is not positive; such a horizon shows its
  ratio and "-", and the verdict rests on the tested ones, which the table
  names. lib/fcomp (atsw-gui) holds the same rule.

**The evaluation of a univariate model, by fuf.**
- `cycle.evaluate(model, data, out)` and the tool `evaluate_univariate`: fuf
  forecasts from every origin after the estimation window, the parameters
  of the model file held, and each forecast is set against the datum that
  came. The file written is an evaluation like those of the other engines
  (`read_evaluation` reads it, source "fuf"; `compare` takes it). A
  univariate model is evaluated by fuf, not by drtran with a copy of the
  series nor by a system of one series.

**The cycle of a service.**
- `cycle.run(registry)`, the command `janus-cycle REGISTRY` and the tool
  `run_cycle`: what is done each time a figure arrives, in one call. Each
  series declares `model` (fuf's input of the estimation window, as
  `fue NAME -f H` wrote it) and `data` (the series to date) instead of
  `out`. fuf forecasts from the last datum with the parameters held, in
  `WORK/YYYY-PP/` (input, `.out`, page in PDF); the reports go on record and
  the pages are written (`SITE/index.html`, `SITE/YYYY-PP.html`,
  `SITE/keys.html`). Nothing is re-estimated. A revision of the data of the
  estimation window is said; a different forecast of an origin on record is
  refused by the archive, and said.
- janus still computes no forecast: fuf does (1.10 or later; `--fuf`,
  `$JANUS_FUF` or the PATH).
- Registry: `model`, `data` per series; `work` and `site` at the top.
- Data that are not final: when the CSV has a column `flag`, the last data
  flagged `e` (estimated) or `p` (provisional) are left out and the origin is
  the last final figure, so the forecast of an origin is made once, with
  the datum that stays. The run says which were left out.
  `provisional = "use"` at the top of the registry takes them.

**The record by chapter and of the whole service.**
- `Archive.pooled` and `Service.record()` (`Pooled`): several series
  together, each error over the standard deviation its forecast announced
  (Z). By horizon: the series and errors in it, MEAN Z (the common bias),
  RMS Z (1 when the models are as wrong as they say) and the errors beyond
  the band. `service_record` takes `registry` and adds these tables.

**The bulletin as a page.**
- `Service.html()` and `Service.write_html(folder)` (module `page`, tool
  `bulletin_page`): the bulletin as one page of HTML that stands alone (no
  script, nothing fetched). Signals first, then each chapter with its
  tracking (the row of a signal marked) and its summary table (forecasts
  shaded); each series opens onto its FORECAST REPORT as the engine wrote
  it. With a period, the page is `YYYY-PP.html`, partial or complete, from
  the archive.
- `keys.html`, written next to it: what date, level, variation, SD, ERR,
  ERR/SD, signal, shading and P+ mean, for a reader who is not a specialist.
- The registry takes `page` per series: where the page the engine drew for
  it is (a file relative to the registry, or a URL). The bulletin links to
  it; janus draws none.

**The archive and the record of the service.**
- `archive_reports` and `Service.archive()`: the FORECAST REPORT of every
  series kept under its origin (`ARCHIVE/SERIES/YYYY-PP.out`), as the engine
  wrote it. No report on record is rewritten: a different one of an origin
  already kept is refused before anything is written. The registry names the
  folder with `archive = "FOLDER"`.
- The bulletin of a PERIOD: `Service.at(period)` puts it together from the
  archive, each series with its report from that origin. The figures of a
  period arrive on different days: while some are missing it is partial and
  lists them; `Service.archive()` keeps it in the call that brings the last
  one, and the one on record is never replaced. `service_bulletin` takes
  `period`.
- `read_archive` and `Archive.record`: each archived forecast against the
  datum that came later, by horizon: N, bias, RMSE, the standard deviation
  the model announced, their ratio, and the errors beyond the band. One step
  ahead it is the ERR the engine writes in the next report. Whether the model
  is in logarithms is read from the table; with another Box-Cox
  transformation the record is refused.
- `ForecastReport.text`: the table as the engine wrote it.
- Tools `archive_service` and `service_record`.

## 0.1.0 (30 Nov 2026)

The first version. janus computes no forecast: it reads what the engines of
the ATSW suite write (fuf, drtran, drvarma, drvec, in C or in their Python
ports) and puts it in one convention, fuf's.

**Models judged by their forecasts.**
- `read_evaluation`: the rolling-origin evaluation of drtran (`-C`), drvarma
  and drvec (`.recursive`), in one shape, the origin as an observation number.
- `compare`: per horizon RMSE, MAE, bias, the ratio against the yardstick and
  Diebold-Mariano with the correction of Harvey, Leybourne and Newbold; the
  numbers of `lib/fcomp`. `balanced=True` judges every horizon on the same
  origins. `compare_several` and `table_several`: several models, one
  yardstick.
- The verdict: a horizon counts only if Diebold-Mariano is significant at 5 %
  and the RMSE are at least 2 % apart.
- Refused: two evaluations scored against different data; a series of another
  name taken for the one asked; a comparison with no observed values.

**The service (SPS).**
- `read_reports`: the FORECAST REPORT of any engine's `.out`.
- `summary`: the summary table of a chapter, with P+.
- `tracking`: each datum against the standard deviation of its one-step
  forecast, marked beyond two; many together are reported as an episode, not
  as a signal, and `track_history` shows them by year.
- `read_service` and `Service.bulletin()`: the bulletin of an origin from a
  TOML registry.

**MCP server** `janus` (extra `mcp`): `compare_forecasts`, `compare_models`,
`forecast_report`, `summary_table`, `tracking_table`, `tracking_history`,
`service_bulletin`.

Run in on eight national CPI series, with the C engines and with the Python
ports. Not here yet: HTML output, the archive by origin, aggregates (TODO.md).
