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
  yardstick if and only if it forecasts better out of sample. Levels are in
  the units of the files.

The MCP server (`janus`, with the extra `janus-tseries[mcp]`) has two tools so
far: `compare_forecasts` and `forecast_report`, which reads back the FORECAST
REPORT of any engine's `.out`.

Not yet: the SPS report and the tracking (function 2).
