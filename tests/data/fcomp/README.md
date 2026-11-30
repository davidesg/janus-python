# The comparison of lib/fcomp, the suite's C library

- `airline_uni.csv`, `airline_wti.csv`: `lib/fcomp/datos` of atsw-gui, the
  `drtran -C` evaluations of the Spanish CPI's airline model alone and with
  the oil price.
- `fcomp_full_precision.txt`: what `fc_compara_csv` gives on them, printed
  with 15 significant figures by a ten-line program linked against
  `lib/fcomp/fcomp.c` (atsw-gui main 1548b95): `h n rmse_a rmse_b ratio dm p`.
