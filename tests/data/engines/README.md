Rolling-origin evaluations written by the C engines of atsw-gui (main at
a5d28f3, built from source), as they come out:

* `drtran_IPC_ES_uni.csv`: `drtran IPC_ES_ext.pre IPC_FR_ext.pre -0 -estwin 216 -f 24 -C FILE`
  (the univariate model of the Spanish CPI; balanced origins 216..239).
* `drvarma_IPC3_diag.recursive`: `drvarma IPC_ES_ext.pre IPC_FR_ext.pre IPC_DE_ext.pre 0 0
  -diagcov -forecast 24 -estwin 216 -o NAME` (the same univariate model inside a
  diagonal system; origins 216..263, not balanced).
* `IPC_ES.txt`: the 263 observations of IPC_ES in that `.pre`.
* `drvec_mm_q1.recursive`: `drvec mink_muskrat 2 1 1 -case 2 -f 4 -estwin 45`.
* `drvec_mm_diag.recursive`: the same with `2 1 0 -diagar -diagma -diagcov`.

The `.pre` are in `engines/drvarma/tests/escalera/data` and the mink-muskrat
data in `engines/drvec/datasets/mauricio`. The numbers the tests expect are
the tables the engines print in their own `.out` for these runs.

For the FORECAST REPORT, the whole `.out` of three runs with the origin moved
(the directory of the `.pre` taken out of the lines that name them, nothing
else touched):

* `drtran_IPC_ES_FR_O240.out`: `drtran IPC_ES_ext.pre IPC_FR_ext.pre -0 -estwin 216 -O 240 -f 6`.
* `drvarma_IPC_ES_FR_O240.out`: `drvarma IPC_ES_ext.pre IPC_FR_ext.pre 0 0 -diagcov -forecast 6 -estwin 216 -O 240`.
* `drvec_mm_q1_O50.out`: `drvec mink_muskrat 2 1 1 -case 2 -f 4 -estwin 45 -O 50`.

The head of the table in these three `.out` is the one the engines write since
30-nov-2026 (`QUARTER /MONTH`, `ANNUAL`); the files were cut the day before,
with `TRIMEST /MONT` and `ANUAL`, and only those two lines were brought up to
date. janus does not read the head.
