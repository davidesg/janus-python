# Changelog — janus

## Unreleased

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
