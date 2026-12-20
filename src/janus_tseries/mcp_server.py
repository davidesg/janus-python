"""janus as an MCP server: the tools an assistant calls.

The library needs nothing; the server needs `mcp` (the extra `janus-tseries[mcp]`).
"""
from __future__ import annotations

import os

from .archive import read_archive
from .compare import (MATERIAL, NotComparable, compare, compare_several,
                      table_several)
from .evaluation import read_evaluation, read_values
from .report import read_reports
from .service import read_service
from .summary import summary
from .tracking import BAND, track, track_history, tracking

_INSTRUCTIONS = """\
You are janus: forecasting and tracking across the ATSW suite (art/fue,
mtram/drtran, sima/drvarma and drvec). Two faces, one origin: looking forward,
the forecast; looking back, what was forecast against what happened.

LANGUAGE. Answer in the user's language. The tools answer in English: translate
what surrounds the tables; the tables stay as they come.

janus COMPUTES NO FORECAST. The engines do, and janus reads the files they
write. If a file is missing, say which engine call writes it; do not make up
its numbers.

THE CONVENTION is fuf's: the error is OBSERVED minus FORECAST. A positive
error: the series came out above its forecast.

THE RULE (compare_forecasts). A larger model (a transfer function over its
univariate model, a VARMA or a VEC over the univariate models, one system
over another) is kept if and only if it forecasts BETTER OUT OF SAMPLE. A
better fit in sample is necessary and not sufficient. The two evaluations
must be of the same series, with the same estimation window, the parameters
held and the origin rolled: the yardstick A first, the model under test B
second. Each engine writes its evaluation so:
  fuf     a UNIVARIATE model: the tool evaluate_univariate (fuf from every
          origin, parameters held). Its input is fuf's file of the
          estimation window: `fue NAME -f H` on the first E data.
  drtran  Y.pre X.pre [-0 | -b -r -s] -estwin E -f H -C FILE.csv
  drvarma Y1.pre Y2.pre ... p q [-diagcov] -forecast H -estwin E -o NAME
          -> NAME.recursive (it has no outcomes: janus takes them from the
          other evaluation)
  drvec   BASE p r q ... -f H -estwin E     -> BASE.recursive
A difference counts at a horizon only when it is significant (Diebold-Mariano)
AND material (the RMSE at least 2 % apart): with many horizons some test
passes on a ratio of 0.998, and that is two models that forecast the same.
With more than two models, compare_models puts them side by side against the
simplest. When the files carry no outcomes (drvarma) give the data of the
series in `actuals`.
Read the table to the user as it is: the ratio and its sign hold at every
horizon. There is a test only where there are at least 5 independent
forecasts (n_eff = n / h, since forecasts h ahead from consecutive origins
overlap); elsewhere the table shows the ratio and "-", and the verdict rests
on the tested horizons alone, as its last lines say. Do not read a verdict
into the untested ones: say that more origins are needed. Run it
on more than one hold-out when the data allow: a verdict that changes sign
between periods IS the finding.

THE SERVICE (summary_table). A forecasting and tracking service is a periodic
operation over many indicators, in chapters. Its summary table has one line
per series: the variation over one year at the last observed end of year and
at the next two, with the standard deviation of each forecast, and P+, the
probability that this year ends above the last one. A P+ near 50 says the
forecast does not tell the two years apart; near 1 or 99, that it does. It is
read from the FORECAST REPORT of each series (forecast_report shows it whole).

TRACKING (tracking_table) comes before forecasting: "what has just happened?"
before "what will happen?". Each new datum is measured against the standard
deviation of its one-step forecast. A datum beyond two standard deviations is
a SIGNAL, not a verdict on the model: say it, and ask what happened that month
(a strike, a tax, a change in the statistic) before proposing to touch the
model; if there is a cause, it is an intervention, and interventions are
art's. MANY data beyond the band are another matter, and the table says it
(TOO MANY): an EPISODE the model does not know (in prices, 2020-2023: the
pandemic and the war in Ukraine) or a change that has stayed. It does not
condemn the model: it calls for intervention analysis of the episode (art)
and a re-estimation with the sample to date; meanwhile the bands and the P+
say less than they claim. tracking_history shows it year by year, from a
rolling-origin evaluation: where the episode begins and whether it has closed. The ERR are errors of true forecasts only if the run held the
estimation window and moved the origin (-estwin E -O g in the engines); with
the parameters estimated on the whole sample they are residuals, and the
table cannot tell: ask how the .out was written if you do not know.

THE REGISTRY (service_bulletin). What makes a service is written once, in a
TOML file: its chapters and, for each series, the engine's .out, its title,
unit, source and comments (what the analyst declares about the forecast: the
interventions, the assumptions). With it one call gives the bulletin of the
origin: the signals first, then each chapter. If the series do not share one
origin the bulletin says so: it is not one bulletin until they do.
bulletin_page writes the same bulletin as a page of HTML for the reader, and
next to it a page of keys (what ERR, SD, P+ and the shading mean). The
registry may give, per series, `page`: where the page the engine drew for it
is; the bulletin links to it. janus draws no page of a series.

THE ARCHIVE (archive_service, service_record). A service publishes its
forecasts before the datum is known, and they are credible because they stay
on record. archive_service keeps the FORECAST REPORT of every series under its
origin; what is on record is never rewritten: if the report of an origin
already kept comes out different, the tool refuses, and it is right to (data
revised or a model changed are the forecast of a later origin; do not look for
a way round). The figures of a period arrive on different days: call
archive_service whenever one arrives, before the next datum of that series.
The bulletin of a PERIOD is put together from the archive (service_bulletin
with `period`): PARTIAL while some series have no figure of that period, and
it lists them; it goes on record by itself in the call that brings the last
one. A partial bulletin is a legitimate reading of what has arrived; say that
it is partial. service_record reads the record back: every archived
forecast against the datum that came later, by horizon. Read RMSE/SD first: 1
is a model as wrong as it says; well above 1, bands and P+ that claim more
than they deliver. With `registry` it adds the chapters and the whole
service, the series pooled in standard deviations (RMS Z reads like RMSE/SD).
A BIAS of one sign at every horizon is a level the model
has not caught up with. With few origins on record say so: a record of six
months is an anecdote, and horizons overlap (N errors are not N independent
ones).

THE CASE OF A SERIES. A service has a catalogue of models and, behind each
model, its analysis written up. When an analysis ends (in art, mtram or
sima), offer to write its case. Two layers of one whole: the GUION is the
exhaustive record and is kept whole; the CASE is written from it, with the
models that embody a decision and the argument from one to the next. YOU
write the prose, in English; janus writes none of it. In order:
  1. case_protocol: read it whole before writing a line. It is the rule.
  2. case_dossier(guion), AFTER the last entry of the guion: every entry,
     and under each model what a reader will see in its sheet (`sheet:`).
     Choose the models that get a name (MNEMONIC.NUMBER); the others are
     checks. Write with the dossier open, not from memory of the analysis.
  3. model_sheets({name: its .inp}, folder): the page fue draws for each
     named model (residuals, acf, the equation with the standard error under
     each coefficient). Read each sheet: the numbers of the prose come from
     the sheets and the guion, never from memory.
  4. Write the case. What the record does not hold (the statistic of a test,
     the external fact of an intervention and its source) is marked
     [MISSING: ...] and asked of the analyst ONCE, all together. Never make
     up a fact or a source.
  5. case_check(case, sheets_folder): the form, what the draft says of
     each model against its sheet, and the record. See every line it finds:
     correct the draft, or tell the analyst why the line does not apply (a
     figure is attributed to the last model named in its paragraph). Then
     hand the draft to the analyst, who corrects it.
WHERE a case lives: next to the guion of its series, in a folder `case`:
models/SERIES/case/SERIES.md and models/SERIES/case/sheets/ (give that
folder to model_sheets). The registry of the service points to it
(`case = "models/SERIES/case/SERIES.md"` in the series) and the cycle then
writes its page in SITE/cases/ and links it from the bulletin; case_page
writes the page alone, to read a draft.
"""


def _evaluation(path: str, series: str, actuals: str):
    ev = read_evaluation(path, series)
    if actuals:
        name = series or (ev.series[0] if len(ev.series) == 1 else "")
        if not name:
            raise ValueError(f"name the series: {path} carries {ev.series}")
        ev = ev.with_actuals(name, read_values(actuals))
    return ev


def compare_forecasts(yardstick: str, model: str, series: str = "",
                      series_in_model: str = "", label_yardstick: str = "A",
                      label_model: str = "B", alpha: float = 0.05,
                      material: float = MATERIAL, balanced: bool = False,
                      actuals: str = "") -> str:
    """Is the larger model kept over its yardstick? By their forecasts.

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
    """
    try:
        a = _evaluation(yardstick, series, actuals)
        b = _evaluation(model, series_in_model or series, actuals)
        c = compare(a, b, series, series_in_model,
                    labels=(label_yardstick, label_model), balanced=balanced)
    except (OSError, ValueError) as e:      # NotComparable is a ValueError
        kind = "NOT COMPARABLE" if isinstance(e, NotComparable) else "NOT READ"
        return f"{kind}: {e}"
    return "```\n" + c.table(alpha, material) + "\n```"


def compare_models(yardstick: str, models: dict[str, str], series: str = "",
                   label_yardstick: str = "A", alpha: float = 0.05,
                   material: float = MATERIAL, balanced: bool = True,
                   actuals: str = "") -> str:
    """Several models against one yardstick, side by side, on one series.

    yardstick: the evaluation of the simplest model. models: label -> path of
    the evaluation of each of the others. The rest as in compare_forecasts;
    here the origins are balanced unless told otherwise, so that the columns
    are read on the same forecasts.

    Returns, per horizon, the RMSE of the yardstick and the ratio of each
    model over it, marked + or - where the difference counts, and the verdict
    of each. For the whole table of one of them, compare_forecasts.
    """
    try:
        a = _evaluation(yardstick, series, actuals)
        cs = compare_several(a, {k: _evaluation(p, series, actuals)
                                 for k, p in models.items()},
                             series, label_yardstick, balanced)
        return "```\n" + table_several(cs, alpha, material) + "\n```"
    except (OSError, ValueError) as e:
        kind = "NOT COMPARABLE" if isinstance(e, NotComparable) else "NOT READ"
        return f"{kind}: {e}"


def forecast_report(out: str, series: str = "") -> str:
    """The FORECAST REPORT (fuf's table) in an engine's .out, read back.

    out: path of the .out of fuf, drtran, drvarma or drvec (C or port).
    series: one series; all of them if empty.
    """
    try:
        reps = read_reports(out)
    except (OSError, ValueError) as e:
        return f"NOT READ: {e}"
    if series:
        reps = [r for r in reps if r.series == series]
        if not reps:
            return f"NOT READ: no FORECAST REPORT of {series!r} in {out}"

    def c(x, w=10):
        return f"{'-':>{w}}" if x is None else f"{x:>{w}.4f}"
    L = []
    for r in reps:
        L += [f"{r.series}: origin {r.origin}, {r.lead} ahead. ERR is observed "
              "minus forecast, one step ahead.", "```",
              f"{'date':>8}{'level':>12}{'sd':>10}{'period':>10}{'sd':>10}"
              f"{'annual':>10}{'sd':>10}{'ERR':>10}"]
        L += [f"{l.date:>8}{l.level:>12.4f}" + "".join(
              c(x) for x in (l.level_sd, l.period, l.period_sd, l.annual,
                             l.annual_sd, l.err)) for l in r.lines]
        L += ["```", ""]
    return "\n".join(L).rstrip()


def summary_table(outs: list[str], chapter: str = "",
                  titles: dict[str, str] | None = None,
                  comments: dict[str, str] | None = None) -> str:
    """The summary table of a chapter of the service, one line per series.

    outs: the .out of the engines (fuf, drtran, drvarma, drvec) with the
    FORECAST REPORT of the series of the chapter; a file with several series
    gives one line each. chapter: its title. titles, comments: by the name of
    the series in its report (a comment is what the analyst declares about the
    forecast: the interventions of the model, the assumptions).

    Per series: the variation over one year at the last observed end of year
    and at the next two, the forecasts with their standard deviation in
    brackets, and P+ (per cent, within 1..99): the probability that the first
    forecast end of year comes out above the last observed one.
    """
    reps = []
    try:
        for o in outs:
            reps += read_reports(o)
    except (OSError, ValueError) as e:
        return f"NOT READ: {e}"
    if not reps:
        return "NOT READ: no .out given"
    return "```\n" + summary(reps, chapter, titles, comments).table() + "\n```"


def tracking_table(outs: list[str], chapter: str = "",
                   titles: dict[str, str] | None = None, band: float = BAND) -> str:
    """How abnormal is the last datum of each series, given its forecast?

    outs: the .out of the engines with the FORECAST REPORT of each series (a
    file with several series gives one line each). chapter, titles: as in
    summary_table. band: the number of standard deviations beyond which a
    datum is marked (2, where fuf draws the lines of its graph of errors).

    Per series: the date of its last datum, its ERR (observed minus forecast,
    one step ahead), the standard deviation of that forecast, their ratio, a
    mark if it is beyond the band, and the data beyond it among those before.
    """
    reps = []
    try:
        for o in outs:
            reps += read_reports(o)
        if not reps:
            return "NOT READ: no .out given"
        k = tracking(reps, chapter, titles, band)
    except (OSError, ValueError) as e:
        return f"NOT READ: {e}"
    return "```\n" + k.table() + "\n```"


def service_bulletin(registry: str, band: float = BAND, period: str = "",
                     archive: str = "") -> str:
    """The bulletin of a service, from its registry.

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
    """
    try:
        svc = read_service(registry)
        if period:
            svc = svc.at(period, archive)
            if not svc.chapters:
                return (f"NOT READ: no series of the service has a report from "
                        f"{period} on record")
        return "```\n" + svc.bulletin(band) + "\n```"
    except (OSError, ValueError) as e:
        return f"NOT READ: {e}"


def bulletin_page(registry: str, folder: str, band: float = BAND,
                  period: str = "", archive: str = "") -> str:
    """Write the bulletin of a service as a page of HTML, with its page of keys.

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
    """
    try:
        svc = read_service(registry)
        if period:
            svc = svc.at(period, archive)
            if not svc.chapters:
                return (f"NOT WRITTEN: no series of the service has a report "
                        f"from {period} on record")
        index, keys = svc.write_html(folder, band)
    except (OSError, ValueError) as e:
        return f"NOT WRITTEN: {e}"
    n = sum(len(c.entries) for c in svc.chapters)
    k = len(svc.signals(band))
    L = [f"Bulletin: {index}", f"Keys: {keys}",
         f"{n} series, {k} signal{'' if k == 1 else 's'}."]
    if svc.missing:
        L.append(f"PARTIAL: {len(svc.missing)} series have no figure of "
                 f"{svc.period} yet.")
    return "\n".join(L)


def evaluate_univariate(model: str, data: str, out: str, fuf: str = "",
                        provisional: str = "skip") -> str:
    """The out-of-sample evaluation of a UNIVARIATE model, by fuf.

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
    """
    from . import cycle
    try:
        name, E, origins, rows = cycle.evaluate(model, data, out, fuf, provisional)
    except (OSError, ValueError) as e:
        return f"NOT RUN: {e}"
    return (f"{name}: {origins} origins after the {E} data of the estimation "
            f"window, {rows} forecasts with their outcome. Written: {out}")


def run_cycle(registry: str, fuf: str = "", band: float = BAND) -> str:
    """One run of the cycle of a service: call it whenever a figure arrives.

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
    """
    from . import cycle
    try:
        return cycle.run(registry, fuf, band).report()
    except (OSError, ValueError) as e:
        return f"NOT RUN: {e}"


def archive_service(registry: str, archive: str = "", band: float = BAND) -> str:
    """Put the service's forecasts on record. Call it whenever a figure arrives.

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
    """
    try:
        svc = read_service(registry)
        done = svc.archive(archive, band)
    except (OSError, ValueError) as e:
        return f"NOT ARCHIVED: {e}"
    new = sum(n for _, _, n in done.series)
    L = [f"{new} on record now, {len(done.series) - new} already there "
         f"({archive or svc.archive_root})."]
    L += [f"  {s} from {o}: {'new' if n else 'already on record'}"
          for s, o, n in done.series]
    L += [f"Bulletin of {p}: {state}" for p, state in done.bulletins]
    return "\n".join(L)


def service_record(archive: str = "", series: str = "", band: float = BAND,
                   registry: str = "") -> str:
    """The record of the service's own errors, from its archive.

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
    """
    try:
        svc = read_service(registry) if registry else None
        arc = read_archive(archive or svc._root(""))
        if svc and not series:
            names = [e.series for c in svc.chapters for e in c.entries
                     if e.series in arc.reports]
        else:
            names = [series] if series else sorted(arc.reports)
        tables = [arc.record(n, band).table() for n in names]
        if svc and not series:
            tables += [p.table() for p in svc.record(arc.root, band)]
        return "\n\n".join("```\n" + t + "\n```" for t in tables)
    except (OSError, ValueError) as e:
        return f"NOT READ: {e}"


def case_protocol() -> str:
    """The protocol for writing up the case of a series: what a case is, the
    dossier, the structure, the sentence, interventions, defects, what never
    appears, the library of cases, and the check before handing over. Read it
    whole before writing; it is drawn from how the theses of the school
    write their cases."""
    from . import case
    return case.protocol()


def case_dossier(guion: str) -> str:
    """The guion of an analysis as the writer of its case needs it.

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
    """
    from . import case
    try:
        return case.dossier(guion)
    except (OSError, ValueError) as e:
        return f"NOT READ: {e}"


def model_sheets(models: dict[str, str], folder: str, fue: str = "",
                 engine: str = "") -> str:
    """The sheet of each named model of a case, drawn by fue.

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
    """
    from . import case
    L = []
    for name, pre in models.items():
        try:
            s = case.sheet(name, pre, folder, fue, engine)
        except (OSError, ValueError) as e:
            L.append(f"{name}: NO SHEET: {e}")
            continue
        L.append(f"{name}: {s.page}" + (f" (and {os.path.basename(s.image)})"
                                        if s.image else "")
                 + (f" and its coefficients ({os.path.basename(s.data)})"
                    if s.data else "")
                 + (" [fue-python and pyfug]" if s.engine == "python" else "")
                 + f"; likelihood {s.logelf:.4f}"
                 + (", as on record" if s.record is not None
                    else ", NOT CHECKED: no .out next to it")
                 + (f"; standard errors within {100 * s.se_gap:.2g}% of the record"
                    if s.se_gap is not None else "")
                 + ("; FROM THE OPTIMUM (.pre): there is no .inp, and the "
                    "standard errors are those of a run that starts at the "
                    "optimum" if s.from_optimum else ""))
    return "\n".join(L) if L else "NO SHEET: no model named"


def case_check(case: str, sheets_folder: str = "") -> str:
    """Check the draft of a case against the protocol before handing it over.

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
    """
    from . import case as _case
    try:
        with open(case, encoding="utf-8") as fh:
            found = _case.check(fh.read(), sheets_folder, case)
    except OSError as e:
        return f"NOT READ: {e}"
    if not found:
        return ("Nothing found by this check. It reads the form, not the "
                "argument: the analyst reads the case.")
    return f"{len(found)} to see:\n" + "\n".join("  " + f for f in found)


def case_page(case: str, folder: str) -> str:
    """Write the page of a case, to read it as it will be published.

    case: the file of the case (Markdown), with its sheets in the folder
    `sheets` next to it. folder: where the page goes (CASE.html, and a folder
    CASE/ with the sheets). The page ends with the sheets of every named
    model, folded. A service does this by itself: a series of the registry
    that declares `case = "models/SERIES/case/SERIES.md"` has its page
    written in SITE/cases/ at every run of the cycle, and the bulletin links
    to it.
    """
    from . import case as _case
    try:
        return "Page: " + _case.write_page(case, folder)
    except (OSError, ValueError) as e:
        return f"NOT WRITTEN: {e}"


def tracking_history(evaluation: str, out: str, series: str, start_year: int,
                     start_period: int = 1, freq: int = 12, log: bool = True,
                     actuals: str = "", band: float = BAND) -> str:
    """Year by year, how many one-step errors fell beyond the band: an episode
    or a change that stays?

    evaluation: the rolling-origin evaluation of the model (drtran -C, drvarma
    or drvec .recursive). out: an .out of the same model with the FORECAST
    REPORT of the series, for its one-step standard deviation. start_year,
    start_period: the date of observation 1. freq: observations per year.
    log: the model is in logarithms (the error is then the log difference in
    per cent, as fuf writes ERR). actuals: the data of the series, when the
    evaluation carries no outcome (drvarma).
    """
    try:
        ev = _evaluation(evaluation, series, actuals)
        reps = [r for r in read_reports(out) if r.series == series]
        if not reps:
            return f"NOT READ: no FORECAST REPORT of {series!r} in {out}"
        t = track_history(ev, series, track(reps[0]).sd, (start_year, start_period),
                          freq, log)
        return "```\n" + t.history(band) + "\n```"
    except (OSError, ValueError) as e:
        return f"NOT READ: {e}"


#: The tools the server registers, in the order it lists them.
TOOLS = (compare_forecasts, compare_models, forecast_report, summary_table,
         tracking_table, tracking_history, service_bulletin, bulletin_page,
         evaluate_univariate, run_cycle, archive_service, service_record,
         case_protocol, case_dossier, model_sheets, case_check, case_page)


def build_server():
    """The MCP server with its tools registered. The rest of the module does
    not need the `mcp` package: only this does."""
    try:
        from mcp.server.fastmcp import FastMCP
    except ImportError:
        raise SystemExit("janus: the MCP server needs the `mcp` package: "
                         "pip install 'janus-tseries[mcp]'") from None
    server = FastMCP("janus — forecasting and tracking across the ATSW suite",
                     instructions=_INSTRUCTIONS)
    # BUG-0002: FastMCP takes no server version, and without one the
    # `initialize` announces the mcp library's ("janus 1.30.0").
    from . import __version__
    server._mcp_server.version = __version__
    for tool in TOOLS:
        server.tool()(tool)
    return server


def __getattr__(name: str):
    # `janus_tseries.mcp_server.mcp`, as art, mtram and sima name theirs: built
    # when asked for, so that importing the tools does not ask for `mcp`.
    if name == "mcp":
        server = build_server()
        globals()["mcp"] = server
        return server
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


# What the tools import when they are called and that loads a DLL: fue (its
# engine and scipy) and pyfug with matplotlib, for the sheets of a case.
PRELOAD = ("fue", "fue.page", "pyfug.graphics.eqpage", "matplotlib.pyplot")


def _preload() -> None:
    """Load BEFORE reading stdin what the tools load when they are called
    (BUG-0001). On Windows a DLL loaded while the server reads stdin from the
    client's pipe waits forever. All of it is optional (janus-tseries[sheets])."""
    import importlib
    import sys
    try:
        import matplotlib
        matplotlib.use("Agg")
    except ImportError:
        pass
    for m in PRELOAD:
        try:
            importlib.import_module(m)
        except ImportError:
            pass
    try:
        sys.modules["fue"].engine_backend()      # the C engine loads when first used
    except Exception:                            # noqa: BLE001
        pass


def main() -> None:
    import sys
    if sys.argv[1:2] in (["--version"], ["-V"]):
        from . import __version__
        print("janus-tseries", __version__)
        return
    if sys.argv[1:2] in (["--help"], ["-h"]):
        print("janus: the MCP server of forecasting and tracking of the ATSW "
              "suite (stdio).\n  janus            run the server\n"
              "  janus --version  the version of janus-tseries\n"
              "Register it with a client: claude mcp add janus janus")
        return
    _preload()
    build_server().run()


if __name__ == "__main__":
    main()
