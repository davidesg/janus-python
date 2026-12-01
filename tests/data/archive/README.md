The FORECAST REPORT of two pairs of series at eight consecutive origins, with
the estimation window held and the origin moved: what a service puts on
record month after month. Written by drtran-python (after 0.2.7, C engines)
on its own fixtures and cut to the tables:

* `ptG.out`, G = 200..207: IPC_ES and WTI, in logarithms
  (`drtran IPC_ES_cadena.pre WTI_autonomo.pre -0 -estwin 180 -O G -f 6`);
  origins 9/2018 to 4/2019.
* `moG.out`: GS1 and FF, in levels
  (`drtran GS1_m01.pre FF_m03.pre -0 -estwin 150 -O G-20 -f 6`);
  origins 12/2004 to 7/2005.

`tests/test_archive.py` archives them and reads the record back.
