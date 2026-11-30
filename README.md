# janus

Forecasting and tracking across the ATSW suite. Two faces, one origin:
looking forward, the forecast; looking back, what was forecast against what
happened.

janus computes no forecast. The engines do (fuf, drtran, drvarma, drvec, in C
or in their Python ports) and janus reads what they write, puts it in one
convention (fuf's: the error is observed minus forecast), compares and
reports.

Status: the beginning. What is here is the comparison of two models by their
out-of-sample errors (`janus_tseries.compare`), which is `lib/fcomp` of the
suite and gives its numbers.
