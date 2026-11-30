# Changelog — janus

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
