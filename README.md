# janus

Forecasting and tracking across the ATSW suite. Two faces, one origin:
looking forward, the forecast; looking back, what was forecast against what
happened.

janus computes no forecast. The engines do (fuf, drtran, drvarma, drvec, in C
or in their Python ports) and janus reads what they write, puts it in one
convention (fuf's: the error is observed minus forecast), compares and
reports.

Status: the beginning. What is here is function 1, two models compared by
their out-of-sample errors:

```python
from janus_tseries import compare, read_evaluation

a = read_evaluation("uni.csv", "CPI")        # drtran -C: the yardstick
b = read_evaluation("system.recursive")      # drvarma or drvec
print(compare(a, b, "CPI", labels=("univariate", "VARMA")).table())
```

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

The MCP server (`janus`, with the extra `janus-tseries[mcp]`) has seven tools:
`compare_forecasts`, `compare_models`, `forecast_report`, which reads back
the FORECAST REPORT of any engine's `.out`, `summary_table`,
`tracking_table`, `tracking_history` and `service_bulletin`.

The page of each series is the engines' own (fuf's report); janus draws none.
