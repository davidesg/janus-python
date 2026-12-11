# TODO — janus

## A forecasting and tracking service on the web

The idea (David, 30 Nov 2026): a public SPS for inflation in the euro area and
the United States, after Treadway's service ("A Monitor and Forecast Service
for the Spanish Economy", Journal of Forecasting 13, 1994) and built on what
the SF_MEG project already has: a registry of national CPI series (headline
and core), an updater with one adapter per statistical institute, and one
univariate model per series built with art.

A service is a periodic operation, not a report. What it publishes each month:

1. point forecasts of every indicator, up to two years ahead;
2. the risk of each (its standard deviation);
3. the information and the assumptions behind each forecast, declared;
4. tracking: how abnormal each new datum is, given what was forecast, with the
   recent history of the service's OWN errors in sight.

Tracking comes first: "what has just happened?" before "what will happen?".
The reader is the reader of the economic press, not the specialist.

### What exists

- Data: the registry and the updater of SF_MEG (INE, INSEE, Destatis, ISTAT,
  CBS, CSO), which says which series changed or were revised.
- Models: the univariate models of each series (art), with their forecasting
  exercise, redone with the C engines and janus.
- The page of each series: fuf's report, which is Treadway's design.
- The bulletin of an origin, in text: `read_service` and `Service.bulletin()`
  (signals, tracking, summary table with P+), from a TOML registry.

### What is missing, in janus

- [x] **HTML output.** The bulletin as a page (`Service.write_html`, tool
      `bulletin_page`): signals first, then each chapter with its tracking
      and its summary table, each series opening onto its FORECAST REPORT
      and linked to the page the engine drew for it (`page` in the
      registry). Plus a page of keys for the reader. Missing: an index of
      the bulletins of a folder, and the pages kept in the archive with the
      text (today the record is the text; a page is written again at will).
- [x] **The archive.** Every report kept with its origin and never
      rewritten (`Service.archive`, tool `archive_service`): it is what makes
      the forecasts credible (they are on record before the datum is known)
      and what the evaluation of the service is made from.
- [x] **The record of the service's own errors**, read from the archive
      (`Archive.record`, tool `service_record`): by series and horizon, bias,
      RMSE against the announced standard deviation, and how often the datum
      fell outside its bands. By chapter and for the whole service the
      series are pooled in standard deviations (`Service.record`). Missing:
      a test that takes into account the overlap of horizons and the
      correlation between the series of a chapter.
- [ ] **Aggregates and identities.** The euro area as the sum of its
      countries: Treadway aggregates the forecasts of the components (it beat
      forecasting the aggregate in every case he tried), with the standard
      deviation under independence. Needs the weights.
- [ ] **Comments from the model.** The interventions of each series read from
      its `.pre` ("S9/89 -17.8"), instead of typed into the registry.
- [x] **Forecast origin shared.** National institutes publish on different
      days. The bulletin is of a reference period and is put together from
      the archive (`Service.at`): partial while figures are missing, on
      record when the last arrives (David, 1 Dec 2026). Left out of the
      first version: numbered partial editions kept on record, the bulletin
      of the day of the datum, and services that mix frequencies (a
      quarterly series never has the origin of a month).
- [ ] The one-line report of random walks, the annual macro table, the mark of
      a provisional datum on fuf's own page (the bulletin marks it: the cycle
      issues a provisional edition with the advance figures and the
      definitive one with the final). And the record of the provisional
      editions against the definitive ones (what the revisions cost). Out of scope until the rest runs.

### What is missing, outside janus

- [ ] An adapter for the CPI of the United States (BLS or FRED) and, if wanted,
      the HICP of the euro area (Eurostat). The registry of SF_MEG holds
      national CPIs, not harmonised ones.
- [x] **The monthly cycle**, one program (`janus-cycle`, tool `run_cycle`,
      in janus by David's decision, 1 Dec 2026): forecast from the new
      origin with the parameters held (fuf), write pages and bulletin,
      archive. It never re-estimates: a new model file is the analyst's.
      Missing: updating the data is still outside (the updater of SF_MEG
      writes the CSV the cycle reads); series whose model has a
      deterministic variable of its own (several columns of data); models
      of the other engines (transfer functions, systems); an index of the
      bulletins of the site.
- [ ] **A protocol for the case of a system** (David, 11 Dec 2026). The
      protocol of the case is univariate; a transfer network (mtram) or a
      VARMA or VEC (sima) has none, and the first analysis documented with
      janus outside the service asked for one. Before writing it: agents
      to study ALL the multivariate analyses of the theses of the school
      (what is told, in what order, which tables and equations), as was
      done for the univariate chapter. To be reviewed with David first.
- [ ] **sima: the guion must hold the numbers, not only the calls** (seen
      writing the pilot cases of the silver systems, 11 Dec 2026). An
      entry of a tool (long_run, impulse_response, estimate_vec,
      test_restriction, identify_cross) records what was called and little
      else ("evidence: relation 1: textbook 3.3; model 2"); the decisions
      carry their reason, the tools do not carry their table. The half-life
      and the responses of the case had to be taken from the transcript of
      the session. For a case to be written from the guion alone, each
      entry should keep the table the tool returned, or point to the file
      that has it (the engine's .out, the job's result). A change in sima
      (its repo, in English, by PR); the dossier of a system in janus
      depends on it.
- [ ] **A study of the change of seasonal profile** (David, 9 Dec 2026). In
      five of the series of the HICP service the seasonal profile or the
      innovation variance changes of regime (euro-area core 2010, German
      core 2015, and the breaks the audit found in the French, Italian and
      Spanish series), and each time the test was written by hand: by
      sub-samples (Chow LR, variance ratio, the annual AR by halves) or with
      harmonics times a step. The second does not fit: fue takes at most 10
      deterministic variables of its own and the whole profile needs 11. To
      study before any tool is written: which test (sub-samples, blocks of
      harmonics, a dated break as a named alternative), how the date is
      searched, what it does to the frequency-by-frequency tests (a break
      reads as stochastic seasonality), and whether the engine's limit
      should move (an engine change: study, C and battery, port). The tool
      itself belongs to art; the autonomous lane never looked for a break
      because nothing asks for one.
- [ ] What is not statistics: the analyst's paragraph of the month and the
      explanation of each signal. The system only points at what asks for one.
- [ ] The conditions of reuse of each institute, before redistributing data.

### From the telemetry of the HICP service (2 to 10 Dec 2026)

What the watch over the run of the service has left open. The numbers are the
findings of `TELEMETRIA.md` in the study of the service; the closed ones (1,
3, 4, 7, 8) are not repeated here. None is touched while the other chat
works: each waits for David's word.

In janus:

- [ ] **`compare_models` with models that name the series differently**
      (13). The evaluations of n00, h01 and h02 of one series carry the
      names of their model files and the tool refuses them; the message
      asks for a parameter only `compare_forecasts` has. Proposed: with one
      series per file, take it under another name when the outcomes agree
      on the common origins, and say which name was taken; an explicit
      `series_in_models` for files with several. Reproduced.
- [ ] **The cycle with a model that carries data columns of its own** (6).
      `read_model` refuses it, so a series whose model has harmonics times
      a regime cannot enter `run_cycle`. Proposed: extend the columns that
      are a known function of time declared in the registry, refuse the
      rest with a clear message. Depends on the study of the change of
      seasonal profile, below.
- [ ] **`forecast_report` on fue's `.out`** (10): "no FORECAST REPORT in it"
      should say that the file is the estimation and that fuf writes the
      report (`fue NAME -f H`, then `fuf forecast_NAME`).
- [ ] **One missing case stops the cycle for every series.** The registry is
      validated whole, so while a case is being rewritten `run_cycle` runs
      for none. To decide: a missing case as a warning of that series, not
      a refusal of the registry.
- [ ] **The forecast evaluation in the record** (14, with art): the
      comparison that decides between the service model and its shadow has
      no field of its own in a model entry of the guion. Either art gives
      one, or janus writes it when it compares, as art writes the tests;
      the dossier of the case then shows it.

In art (no PR without David's permission):

- [ ] **A tool for the stability of a model** (11, and the audit of the
      autonomous lane): change of seasonal profile, of variance, of the
      regular structure, by sub-samples. Written by hand in five series,
      with a different script each time. Waits for the study.
- [ ] **Moving ONE frequency both ways** (12). `meg_reformulate` takes a
      frequency from deterministic to stochastic; the way back is done by
      editing the `.inp` as text, four times in two days and each with a
      format error. In general: adding or removing a deterministic term of
      an estimated model should not need the file edited.
- [ ] **`guided_intervention` with a date outside the detected episodes**
      (2, 5): it refuses a date the analyst declares with a reason.
- [ ] **A field for the evaluation in a model entry** (14): `guion_annotate`
      takes `evidencia` only on nodes, and nothing else fits.
- [ ] Regressors of the analyst's own are labelled "custom" in the equation
      (6); the origin and the method of the standard errors are not in the
      rows of tests the guion records.
- [ ] A false warning, "form without going through the ladder", when an
      annual date is written "2017" and not "1/2017"; omegas printed in two
      scales in one answer.

In the engines (a change of engine: study, C and battery, port):

- [ ] **fue takes at most 10 deterministic variables of its own** (11); the
      whole seasonal profile times a step needs 11. Twice in two days.
      Whether the limit moves is part of the study.
- [ ] **fue-python: an ill-formed `.inp` gives a raw traceback** (9), where
      the C names the line and what it expected.
- [ ] `fue -h` is taken for a file name ("Error opening input file:
      -h.inp"); without arguments it does print the usage.
- [ ] fuf evaluating from a rolling origin by itself (1): today janus calls
      it once per origin, which is enough at the decimals of its table.
- [ ] The standard error of the mean is drawn shifted to the right on fue's
      sheet.

### Where, and how it reaches people

- A static site, regenerated by a scheduled job after each release of data:
  a public repository with the registry, the models and the generated site
  (GitHub Pages and its scheduler, a domain of its own). No server to keep;
  the history of the repository is the dated archive.
- A short monthly bulletin (one page): the signals, the summary table and two
  paragraphs of the analyst. By mail and as a PDF on the site.
- The day of the datum: published within hours of each national CPI, with the
  question that matters that day ("is today's figure abnormal?").
- Forecasts and errors downloadable as CSV, so that others can quote and
  compare.
- The method documented by the SF_MEG paper; the software open (the suite).

### Order

1. First version of janus, run in on the series of SF_MEG (done).
2. HTML output and the archive by origin (done).
3. The monthly cycle (the program: done), run by hand and in private for
   two or three months.
4. Open the site once it has some months of its own record to show.

## First version (0.1.0): done, 30 Nov 2026

- [x] End to end on a real case: eight of the ten national CPI series of
      SF_MEG (registry, bulletin at two consecutive origins, each base model
      against the airline).
- [x] The tools called through the MCP server by a client that speaks the
      protocol (all seven, and the refusals). Still to do by hand: one session
      of an assistant that uses them with no script.
- [x] The files of the Python ports read like those of the C engines
      (`tests/data/ports`). drtran-python needs the version that writes fuf's
      table in its `.out` (after 0.2.7).
- [x] CHANGELOG, a README for the user with one whole example, version 0.1.0.
- [x] A clean install of the wheel on Python 3.10 to 3.13, with and without
      the `mcp` extra.

Not published: no remote, no PyPI, until David says.
