"""janus as an MCP server: the tools an assistant calls.

The library needs nothing; the server needs `mcp` (the extra `janus-tseries[mcp]`).
"""
from __future__ import annotations

from .compare import NotComparable, compare
from .evaluation import read_evaluation
from .report import read_reports

_INSTRUCTIONS = """\
You are janus: forecasting and tracking across the ATSW suite (art/fue,
mtram/drtran, sima/drvarma and drvec). Two faces, one origin: looking forward,
the forecast; looking back, what was forecast against what happened.

LANGUAGE. Answer in the user's language. The tools answer in English: translate
what surrounds the tables; the tables stay as they come.

janus COMPUTES NO FORECAST. The engines do, and janus reads the files they
write. If a file is missing, say which engine call writes it; do not make up
its numbers.

THE CONVENTION is fuf's: the error is OBSERVED minus FORECAST. A positive
error: the series came out above its forecast.

THE RULE (compare_forecasts). A larger model (a transfer function over its
univariate model, a VARMA or a VEC over the univariate models, one system
over another) is kept if and only if it forecasts BETTER OUT OF SAMPLE. A
better fit in sample is necessary and not sufficient. The two evaluations
must be of the same series, with the same estimation window, the parameters
held and the origin rolled: the yardstick A first, the model under test B
second. Each engine writes its evaluation so:
  drtran  Y.pre X.pre [-0 | -b -r -s] -estwin E -f H -C FILE.csv
  drvarma Y1.pre Y2.pre ... p q [-diagcov] -forecast H -estwin E -o NAME
          -> NAME.recursive (it has no outcomes: janus takes them from the
          other evaluation)
  drvec   BASE p r q ... -f H -estwin E     -> BASE.recursive
Read the table to the user as it is: the ratio and its sign hold at every
horizon; p is strong at short horizons and weak where n_eff is small. Run it
on more than one hold-out when the data allow: a verdict that changes sign
between periods IS the finding.
"""


def compare_forecasts(yardstick: str, model: str, series: str = "",
                      series_in_model: str = "", label_yardstick: str = "A",
                      label_model: str = "B", alpha: float = 0.05) -> str:
    """Is the larger model kept over its yardstick? By their forecasts.

    yardstick, model: paths of two rolling-origin evaluations written by the
    engines (drtran -C CSV, drvarma or drvec .recursive), the simpler model
    first. series: the series to judge, by its name in the files (a drtran CSV
    carries one series and no name: then `series` names it). series_in_model:
    its name in the second file, when it differs.

    Returns, horizon by horizon, n, n_eff, the RMSE of each, the ratio,
    Diebold-Mariano with its p, the reading, and the verdict of the rule.
    """
    try:
        a = read_evaluation(yardstick, series)
        b = read_evaluation(model, series_in_model or series)
        c = compare(a, b, series, series_in_model,
                    labels=(label_yardstick, label_model))
    except (OSError, ValueError) as e:      # NotComparable is a ValueError
        kind = "NOT COMPARABLE" if isinstance(e, NotComparable) else "NOT READ"
        return f"{kind}: {e}"
    return "```\n" + c.table(alpha) + "\n```"


def forecast_report(out: str, series: str = "") -> str:
    """The FORECAST REPORT (fuf's table) in an engine's .out, read back.

    out: path of the .out of fuf, drtran, drvarma or drvec (C or port).
    series: one series; all of them if empty.
    """
    try:
        reps = read_reports(out)
    except (OSError, ValueError) as e:
        return f"NOT READ: {e}"
    if series:
        reps = [r for r in reps if r.series == series]
        if not reps:
            return f"NOT READ: no FORECAST REPORT of {series!r} in {out}"

    def c(x, w=10):
        return f"{'-':>{w}}" if x is None else f"{x:>{w}.4f}"
    L = []
    for r in reps:
        L += [f"{r.series}: origin {r.origin}, {r.lead} ahead. ERR is observed "
              "minus forecast, one step ahead.", "```",
              f"{'date':>8}{'level':>12}{'sd':>10}{'period':>10}{'sd':>10}"
              f"{'annual':>10}{'sd':>10}{'ERR':>10}"]
        L += [f"{l.date:>8}{l.level:>12.4f}" + "".join(
              c(x) for x in (l.level_sd, l.period, l.period_sd, l.annual,
                             l.annual_sd, l.err)) for l in r.lines]
        L += ["```", ""]
    return "\n".join(L).rstrip()


def main() -> None:
    try:
        from mcp.server.fastmcp import FastMCP
    except ImportError:
        raise SystemExit("janus: the MCP server needs the `mcp` package: "
                         "pip install 'janus-tseries[mcp]'") from None
    server = FastMCP("janus — forecasting and tracking across the ATSW suite",
                     instructions=_INSTRUCTIONS)
    server.tool()(compare_forecasts)
    server.tool()(forecast_report)
    server.run()


if __name__ == "__main__":
    main()
