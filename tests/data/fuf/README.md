The FORECAST REPORT of fuf C (atsw-gui, `engines/fuf`) for four inputs of its
corpus, cut from the `.out` from `FORECAST REPORT:` to the closing border:

* `FR_CPI.fuf.out`: monthly, origin 12/2019, two years ahead.
* `IPC_ES_m02.out`: monthly, origin 11/2023, two years ahead.
* `forecast_RIPC.2.out`: monthly, origin 6/2008, one year ahead.
* `MINK_m01_anual.out`: annual, origin 1911, ten years ahead.

`tests/test_summary.py` builds the summary table from them.
