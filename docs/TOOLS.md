# `janus` — MCP tool reference

*Generated from the docstrings by `tools/gen_tools_md.py`. Do not edit by hand — edit the docstring.*

**17 tools.** In an MCP server the docstring is what the model reads, so this page and the instruction the model receives are the same text by construction.

---

| tool | what it answers |
|---|---|
| [`archive_service`](#archive-service) | Put the service's forecasts on record. Call it whenever a figure arrives. |
| [`bulletin_page`](#bulletin-page) | Write the bulletin of a service as a page of HTML, with its page of keys. |
| [`case_check`](#case-check) | Check the draft of a case against the protocol before handing it over. |
| [`case_dossier`](#case-dossier) | The guion of an analysis as the writer of its case needs it. |
| [`case_page`](#case-page) | Write the page of a case, to read it as it will be published. |
| [`case_protocol`](#case-protocol) | The protocol for writing up the case of a series: what a case is, the |
| [`compare_forecasts`](#compare-forecasts) | Is the larger model kept over its yardstick? By their forecasts. |
| [`compare_models`](#compare-models) | Several models against one yardstick, side by side, on one series. |
| [`evaluate_univariate`](#evaluate-univariate) | The out-of-sample evaluation of a UNIVARIATE model, by fuf. |
| [`forecast_report`](#forecast-report) | The FORECAST REPORT (fuf's table) in an engine's .out, read back. |
| [`model_sheets`](#model-sheets) | The sheet of each named model of a case, drawn by fue. |
| [`run_cycle`](#run-cycle) | One run of the cycle of a service: call it whenever a figure arrives. |
| [`service_bulletin`](#service-bulletin) | The bulletin of a service, from its registry. |
| [`service_record`](#service-record) | The record of the service's own errors, from its archive. |
| [`summary_table`](#summary-table) | The summary table of a chapter of the service, one line per series. |
| [`tracking_history`](#tracking-history) | Year by year, how many one-step errors fell beyond the band: an episode |
| [`tracking_table`](#tracking-table) | How abnormal is the last datum of each series, given its forecast? |

---

## `archive_service`

**Arguments**

| name | type | required | default |
|---|---|---|---|
| `registry` | string | yes | — |
| `archive` | string | no | `` |
| `band` | number | no | `2.0` |

Put the service's forecasts on record. Call it whenever a figure arrives.

    registry: the TOML file of the service. archive: the folder of the
    archive; when empty, the one the registry names (`archive = "FOLDER"` at
    its top, relative to it).

    Keeps the FORECAST REPORT of each series as ARCHIVE/SERIES/YYYY-PP.out.
    No report on record is rewritten: one already kept and identical is left;
    one that differs stops the call before anything is written. The bulletin
    of a period is put together from the archive and kept as
    ARCHIVE/bulletins/YYYY-PP.txt in the call that brings its last series;
    until then it is partial and is not kept (service_bulletin with `period`
    shows it).

---

## `bulletin_page`

**Arguments**

| name | type | required | default |
|---|---|---|---|
| `registry` | string | yes | — |
| `folder` | string | yes | — |
| `band` | number | no | `2.0` |
| `period` | string | no | `` |
| `archive` | string | no | `` |

Write the bulletin of a service as a page of HTML, with its page of keys.

    registry, band, period, archive: as in service_bulletin (with `period`,
    the bulletin of that period put together from the archive; partial if
    some series have no figure of it yet). folder: where the pages are
    written; it is created if missing.

    Writes FOLDER/index.html (FOLDER/YYYY-PP.html with `period`) and
    FOLDER/keys.html, what each column means for a reader who is not a
    specialist. The page stands alone (no script, nothing fetched): signals
    first, then each chapter with its tracking and its summary table; each
    series opens onto its FORECAST REPORT as the engine wrote it, and links
    to the page the engine drew for it when the registry gives it (`page`, a
    file relative to the registry or a URL). A page already there is
    replaced: the record of the service is the archive, not these pages.

---

## `case_check`

**Arguments**

| name | type | required | default |
|---|---|---|---|
| `case` | string | yes | — |
| `sheets_folder` | string | no | `` |

Check the draft of a case against the protocol before handing it over.

    case: the file of the draft (Markdown). sheets_folder: where its sheets
    are. It reads THE FORM: first person, verbs of process, information
    criteria, the computation, names of tools, certainties the vocabulary
    does not have, what is still [MISSING], the length, the difficulties
    against the closed list, the closing, the key to the guion.
    With the sheets it reads WHAT THE DRAFT SAYS OF ITS MODELS against
    their text output: every model named has its sheet; the residuals
    beyond three standard deviations and the acf bars outside the bands of
    the final model and of the alternative are named; "within the bands",
    "all significant" and "no evidence of misspecification" against the
    sheet of the model they are said of; a Q, a residual with its date and
    a coefficient with its standard error against the sheet.
    With the guion of the header line "Record" (found from the folder of
    the case upwards): the final model is adopted there, the case is later
    than its last entry, and every likelihood ratio is the statistic of a
    test on record or twice the difference of the likelihoods of two
    models of the record.
    A figure is attributed to the last model named in its paragraph, so
    what it finds is to be seen, not an error proved. It does not judge
    the argument.

---

## `case_dossier`

**Arguments**

| name | type | required | default |
|---|---|---|---|
| `guion` | string | yes | — |

The guion of an analysis as the writer of its case needs it.

    guion: the `guion.json` the analysis kept (art, mtram, sima). Every
    entry in order: its decision, its reason, what was found wrong, the
    statistics of its model and the name of its files. Under each model,
    the lines `sheet:` are what a reader will see in its sheet, read from
    its text output: the coefficients below twice their standard error, the
    intervention operators coefficient by coefficient, the residual mean,
    every residual beyond three standard deviations with its date, the bars
    of the acf and of the pacf outside their bands, Q with its lag and its
    degrees of freedom, the correlations of 0.7 or more. Ask for the
    dossier AFTER the last entry of the guion and write with it open: a
    paragraph says nothing its list contradicts. Information criteria are
    left out: they do not enter a case.

---

## `case_page`

**Arguments**

| name | type | required | default |
|---|---|---|---|
| `case` | string | yes | — |
| `folder` | string | yes | — |

Write the page of a case, to read it as it will be published.

    case: the file of the case (Markdown), with its sheets in the folder
    `sheets` next to it. folder: where the page goes (CASE.html, and a folder
    CASE/ with the sheets). The page ends with the sheets of every named
    model, folded. A service does this by itself: a series of the registry
    that declares `case = "models/SERIES/case/SERIES.md"` has its page
    written in SITE/cases/ at every run of the cycle, and the bulletin links
    to it.

---

## `case_protocol`

The protocol for writing up the case of a series: what a case is, the
    dossier, the structure, the sentence, interventions, defects, what never
    appears, the library of cases, and the check before handing over. Read it
    whole before writing; it is drawn from how the theses of the school
    write their cases.

---

## `compare_forecasts`

**Arguments**

| name | type | required | default |
|---|---|---|---|
| `yardstick` | string | yes | — |
| `model` | string | yes | — |
| `series` | string | no | `` |
| `series_in_model` | string | no | `` |
| `label_yardstick` | string | no | `A` |
| `label_model` | string | no | `B` |
| `alpha` | number | no | `0.05` |
| `material` | number | no | `0.02` |
| `balanced` | boolean | no | `False` |
| `actuals` | string | no | `` |

Is the larger model kept over its yardstick? By their forecasts.

    yardstick, model: paths of two rolling-origin evaluations written by the
    engines (drtran -C CSV, drvarma or drvec .recursive), the simpler model
    first. series: the series to judge, by its name in the files (a drtran CSV
    carries one series and no name: then `series` names it). series_in_model:
    its name in the second file, when it differs.
    material: a difference counts only if the RMSE are at least this far
    apart (0.02: 2 %), besides Diebold-Mariano at `alpha`.
    balanced: judge every horizon on the same origins (those with all of them).
    actuals: a text file with the data of the series, one observation per line
    (or a date,value CSV), in the units of the forecasts. Needed when neither
    file carries the outcomes: drvarma writes none.

    Returns, horizon by horizon, n, n_eff, the RMSE of each, the ratio,
    Diebold-Mariano with its p, the reading, and the verdict of the rule.

---

## `compare_models`

**Arguments**

| name | type | required | default |
|---|---|---|---|
| `yardstick` | string | yes | — |
| `models` | object | yes | — |
| `series` | string | no | `` |
| `label_yardstick` | string | no | `A` |
| `alpha` | number | no | `0.05` |
| `material` | number | no | `0.02` |
| `balanced` | boolean | no | `True` |
| `actuals` | string | no | `` |

Several models against one yardstick, side by side, on one series.

    yardstick: the evaluation of the simplest model. models: label -> path of
    the evaluation of each of the others. The rest as in compare_forecasts;
    here the origins are balanced unless told otherwise, so that the columns
    are read on the same forecasts.

    Returns, per horizon, the RMSE of the yardstick and the ratio of each
    model over it, marked + or - where the difference counts, and the verdict
    of each. For the whole table of one of them, compare_forecasts.

---

## `evaluate_univariate`

**Arguments**

| name | type | required | default |
|---|---|---|---|
| `model` | string | yes | — |
| `data` | string | yes | — |
| `out` | string | yes | — |
| `fuf` | string | no | `` |
| `provisional` | string | no | `skip` |

The out-of-sample evaluation of a UNIVARIATE model, by fuf.

    model: the input file of fuf that `fue NAME -f H` wrote on the estimation
    window (E data): its parameters and innovation variance are held. data:
    the series to date (a column of numbers, or a CSV with `date` and
    `value`). out: the file to write.

    fuf forecasts H ahead from every origin E, E + 1, ... and each forecast
    is set against the datum that came. The file written is an evaluation
    like those of the other engines: give it to compare_forecasts or
    compare_models (two univariate models of one series, or the univariate
    yardstick of a transfer function or a system). This is how a univariate
    model is evaluated: not with drtran and a copy of the series, nor with a
    system of one series.

---

## `forecast_report`

**Arguments**

| name | type | required | default |
|---|---|---|---|
| `out` | string | yes | — |
| `series` | string | no | `` |

The FORECAST REPORT (fuf's table) in an engine's .out, read back.

    out: path of the .out of fuf, drtran, drvarma or drvec (C or port).
    series: one series; all of them if empty.

---

## `model_sheets`

**Arguments**

| name | type | required | default |
|---|---|---|---|
| `models` | object | yes | — |
| `folder` | string | yes | — |
| `fue` | string | no | `` |
| `engine` | string | no | `` |

The sheet of each named model of a case, drawn by fue.

    models: {name in the case: path of its `.inp` (or of its `.pre`: the
    `.inp` of the same name next to it is the one run)}, the name as
    MNEMONIC.NUMBER ("EAH.11"). folder: where the sheets go (EAH11.pdf, and
    EAH11.png when pdftocairo is installed, EAH11.out). fue: the program;
    $JANUS_FUE or the one in the PATH when empty (1.14 or later).
    engine: who draws the page, "c" (the program fue) or "python"
    (fue-python and pyfug: no program needed, and the coefficients of the
    sheet are left as data in EAH11.json). Empty: the program fue, and
    python only when there is no program. The page is the same, but in
    Python the estimation is another run, and its standard errors may not
    be those on record: read the "within N% of the record" of the line.

    A sheet is the page of the model: standardised residuals, their acf and
    pacf with Q, the equation with the standard error under each
    coefficient, the residuals beyond three standard deviations. fue
    estimates the `.inp` again, from its starting values, as the first
    time: not the `.pre`, which is the optimum, where the search hardly
    iterates and the variance matrix is that of another run. The likelihood
    must be the one of the `.out` on record next to it, or the sheet is
    refused. With no `.inp` the `.pre` is run, and the line says so.

---

## `run_cycle`

**Arguments**

| name | type | required | default |
|---|---|---|---|
| `registry` | string | yes | — |
| `fuf` | string | no | `` |
| `band` | number | no | `2.0` |

One run of the cycle of a service: call it whenever a figure arrives.

    registry: the TOML file of the service. Each series the cycle forecasts
    declares, instead of `out`, `model` (the input file of fuf that
    `fue NAME -f H` wrote on the estimation window: parameters, innovation
    variance and the data of that window) and `data` (the series to date: a
    column of numbers, or a CSV with `date` and `value`). At the top of the
    registry, optionally, `archive`, `work` and `site` (folders).
    fuf: the program; when empty, $JANUS_FUF, or else fuf or fuf-py (the
    port pip installs with fue), in the PATH or beside this Python.

    For each series: fuf forecasts from the last datum with the parameters of
    the model file, in WORK/YYYY-PP/ (its input, its .out, its page in PDF).
    Nothing is re-estimated. Then the reports are put on record (as
    archive_service) and the pages written: SITE/index.html, the bulletin of
    each period of this run (SITE/YYYY-PP.html) and SITE/keys.html.
    Says, per series, whether data of the estimation window were revised,
    and which last data were left out for not being final (a column `flag`
    in the CSV with `e` or `p`). Those are ADVANCE figures (a flash
    estimate), and they give two editions. The DEFINITIVE one is that of
    the last final figure (SITE/YYYY-PP.html; the one on record, the one
    the service is judged by), with each advance figure tracked against its
    forecast. The PROVISIONAL one is the service speaking when the advance
    arrives: the forecasts made from it, the flag next to every date that
    is not final (SITE/index.html and SITE/YYYY-PP.e.html; kept apart in
    the archive). When the final figure comes, run the cycle again: the
    definitive edition of that period is made, and the provisional one
    stays as issued. Do NOT set `provisional = "use"` to forecast from a
    flash: that puts a figure that will change on record as if it were
    final. "skip" leaves the advance figures out altogether.

---

## `service_bulletin`

**Arguments**

| name | type | required | default |
|---|---|---|---|
| `registry` | string | yes | — |
| `band` | number | no | `2.0` |
| `period` | string | no | `` |
| `archive` | string | no | `` |

The bulletin of a service, from its registry.

    registry: path of the TOML file of the service: its name and, by chapter,
    each series with the engine's `out` (relative to the registry), `series`
    (if the .out has several), `title`, `unit`, `source` and `comments`.
    period: a date ("5/2026"). Then the bulletin of that period is put
    together from the archive (`archive`, or the one the registry names): each
    series with its report from that origin, as on record. If some series
    have no figure of that period yet, the bulletin is PARTIAL and lists them.
    Without period: from the .out files as they are now.

    Returns the signals first (the last data beyond `band` standard
    deviations) and then, chapter by chapter, the tracking table, the summary
    table and what is declared of each series.

---

## `service_record`

**Arguments**

| name | type | required | default |
|---|---|---|---|
| `archive` | string | no | `` |
| `series` | string | no | `` |
| `band` | number | no | `2.0` |
| `registry` | string | no | `` |

The record of the service's own errors, from its archive.

    archive: the folder archive_service writes. series: one series; all of
    them if empty. registry: the TOML file of the service; then, after the
    series, its chapters and the whole service (and `archive` may be left
    empty when the registry names it).

    Per series and horizon: N forecasts that have met their datum, their mean
    error (BIAS) and RMSE, the standard deviation the model announced (SD),
    RMSE/SD, and how many errors fell beyond `band` standard deviations
    against how many the model announces. Error: observed minus forecast, in
    per cent when the model is in logarithms and in the units of the series
    otherwise, as fuf writes ERR.

    Per chapter and for the service the series are pooled, each error over
    the standard deviation its forecast announced (Z): MEAN Z, the common
    bias in standard deviations, and RMS Z, 1 when the models are together
    as wrong as they say. Errors of neighbouring origins and of series of one
    chapter are not independent: N is not N independent errors.

---

## `summary_table`

**Arguments**

| name | type | required | default |
|---|---|---|---|
| `outs` | array | yes | — |
| `chapter` | string | no | `` |
| `titles` | — | no | `None` |
| `comments` | — | no | `None` |

The summary table of a chapter of the service, one line per series.

    outs: the .out of the engines (fuf, drtran, drvarma, drvec) with the
    FORECAST REPORT of the series of the chapter; a file with several series
    gives one line each. chapter: its title. titles, comments: by the name of
    the series in its report (a comment is what the analyst declares about the
    forecast: the interventions of the model, the assumptions).

    Per series: the variation over one year at the last observed end of year
    and at the next two, the forecasts with their standard deviation in
    brackets, and P+ (per cent, within 1..99): the probability that the first
    forecast end of year comes out above the last observed one.

---

## `tracking_history`

**Arguments**

| name | type | required | default |
|---|---|---|---|
| `evaluation` | string | yes | — |
| `out` | string | yes | — |
| `series` | string | yes | — |
| `start_year` | integer | yes | — |
| `start_period` | integer | no | `1` |
| `freq` | integer | no | `12` |
| `log` | boolean | no | `True` |
| `actuals` | string | no | `` |
| `band` | number | no | `2.0` |

Year by year, how many one-step errors fell beyond the band: an episode
    or a change that stays?

    evaluation: the rolling-origin evaluation of the model (drtran -C, drvarma
    or drvec .recursive). out: an .out of the same model with the FORECAST
    REPORT of the series, for its one-step standard deviation. start_year,
    start_period: the date of observation 1. freq: observations per year.
    log: the model is in logarithms (the error is then the log difference in
    per cent, as fuf writes ERR). actuals: the data of the series, when the
    evaluation carries no outcome (drvarma).

---

## `tracking_table`

**Arguments**

| name | type | required | default |
|---|---|---|---|
| `outs` | array | yes | — |
| `chapter` | string | no | `` |
| `titles` | — | no | `None` |
| `band` | number | no | `2.0` |

How abnormal is the last datum of each series, given its forecast?

    outs: the .out of the engines with the FORECAST REPORT of each series (a
    file with several series gives one line each). chapter, titles: as in
    summary_table. band: the number of standard deviations beyond which a
    datum is marked (2, where fuf draws the lines of its graph of errors).

    Per series: the date of its last datum, its ERR (observed minus forecast,
    one step ahead), the standard deviation of that forecast, their ratio, a
    mark if it is beyond the band, and the data beyond it among those before.

---
