The same runs as `../engines` and `../fuf`, written by the PYTHON PORTS of the
engines (pure Python, the main branch of each on 30 Nov 2026), to check that
janus reads the files of either:

* `drvarma_py_IPC_ES_FR_O240.out`: drvarma-python, the command of
  `../engines/drvarma_IPC_ES_FR_O240.out`. Whole.
* `drtran_py_IPC_ES_FR_O240.out`: drtran-python, the command of
  `../engines/drtran_IPC_ES_FR_O240.out`. Whole. It needs the port that
  writes fuf's table in the `.out` (drtran-python after 0.2.7); before it the
  port wrote a table of its own, which janus does not read.
* `fuf_py_FR_CPI.fuf.out`: `fuf-py FR_CPI.fuf`, cut like `../fuf/FR_CPI.fuf.out`.
* `drvec_c_mm_O55.out` and `drvec_py_mm_O55.out`: drvec C and drvec-python on
  `mmpre.mink.pre mmpre.muskrat.pre 2 0 1 -case 2 -f 4 -estwin 50 -O 55` (the
  port takes one `.pre` per series, not the `.inp` of `../engines`), cut to the
  two reports.

The `.recursive` of drvarma-python and drvec-python and the `-C` CSV of
drtran-python have the format of the C's and differ, at most, in the last
figure written.
