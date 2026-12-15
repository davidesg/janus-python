"""What a reader sees in the sheet of a model, read from the `.out` of fue.

The sheet of a model is the page fue draws and the text output beside it
(its `.out`). The protocol of the case asks that nothing be said of a
presented model that its sheet contradicts: this module reads the text
output and gives the list a reader would make with the sheet open:
coefficients smaller than twice their standard error, bars of the acf and
of the pacf outside their bands, the residuals beyond three standard
deviations, the residual mean, the correlations between estimates of 0.7 or
more, and Q where the program prints it.

janus computes nothing here: every figure is one the program printed. The
only arithmetic is a ratio (a coefficient over its standard error, a
residual over the standard deviation of the residuals), as the sheet shows
them.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field

_PARAM = re.compile(r"^\s+(-?\d+\.\d+)(?:\s+\(\s*(\d+\.\d+)\)\s+\[\s*(\d+)\])?\s*$")
_ACF = re.compile(r"^\s*(\d+)\s+(-?\d+\.\d+)\s+[|+].*?[|+]\s*(?:(-?\d+\.\d+)\s+(-?\d+))?\s*$")
_RESID = re.compile(r"^\s*(\d+)\s+(\d{1,2}/\d{4}|\d{4}|\d+)\s*@?[|+].*[|+]@?\s*(-?\d+\.\d+)\s*$")
_STAT = re.compile(r"^\s*([A-Z][A-Za-z -]+?):\s+(-?\d+\.\d+)")


@dataclass
class Coefficient:
    block: str          # "Omegas for deterministic variable 3", "Mean parameter (mu)"
    value: float
    se: float | None    # None: fixed
    index: int | None   # its place in the parameter vector

    @property
    def t(self) -> float | None:
        return self.value / self.se if self.se else None


@dataclass
class SheetFacts:
    """The text output of one model."""
    path: str = ""
    coefficients: list[Coefficient] = field(default_factory=list)
    logelf: float | None = None
    sigma: float | None = None
    nobs: int | None = None                 # of the residuals
    first: str = ""                         # their first and last date
    last: str = ""
    mean: float | None = None
    se_mean: float | None = None
    sd: float | None = None
    jarque_bera: float | None = None
    residuals: list[tuple[int, str, float]] = field(default_factory=list)
    acf: list[tuple[int, float]] = field(default_factory=list)
    acf_band: float | None = None
    pacf: list[tuple[int, float]] = field(default_factory=list)
    pacf_band: float | None = None
    q: list[tuple[int, float, int]] = field(default_factory=list)   # lag, Q, d.f.
    correlations: list[str] = field(default_factory=list)
    hessian: str = ""

    def standardized(self) -> list[tuple[int, str, float]]:
        """The residuals over their own standard deviation, about their own
        mean: as the table and the graph of the sheet have them."""
        if not self.sd:
            return []
        m = self.mean or 0.0
        return [(n, d, (v - m) / self.sd) for n, d, v in self.residuals]

    def beyond(self, k: float = 3.0) -> list[tuple[int, str, float]]:
        return [r for r in self.standardized() if abs(r[2]) >= k]

    def largest(self) -> tuple[int, str, float] | None:
        z = self.standardized()
        return max(z, key=lambda r: abs(r[2])) if z else None

    def weak(self) -> list[Coefficient]:
        """The estimated coefficients smaller than twice their standard error."""
        return [c for c in self.coefficients if c.se and abs(c.value) < 2.0 * c.se]

    def out_of_band(self, which: str = "acf") -> list[tuple[int, float]]:
        rows, band = ((self.acf, self.acf_band) if which == "acf"
                      else (self.pacf, self.pacf_band))
        return [r for r in rows if band is not None and abs(r[1]) > band]


def read_out(path: str) -> SheetFacts:
    """The text output of fue for one model."""
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            L = fh.read().split("\n")
    except OSError as e:
        raise ValueError(f"{path}: not read ({e})") from None
    f = SheetFacts(path=path)
    block, section = "", ""
    for k, l in enumerate(L):
        s = l.strip()
        if re.match(r"(Omegas|Deltas) for deterministic variable \d+:|"
                    r"Coefficients for .*factor \d+.*:|Mean parameter \(mu\):", s):
            block, section = s.rstrip(":"), "params"
            continue
        if section == "params":
            m = _PARAM.match(l)
            if m:
                f.coefficients.append(Coefficient(
                    block, float(m.group(1)),
                    float(m.group(2)) if m.group(2) else None,
                    int(m.group(3)) if m.group(3) else None))
                continue
            if s:
                section = ""
        m = re.match(r"(logelf|sigma)\s*:\s*(-?\d+\.\d+)", s)
        if m:
            setattr(f, m.group(1), float(m.group(2)))
        if s.startswith("Standard errors:"):
            f.hessian = s.split(":", 1)[1].strip()
        if s.startswith("Correlations greater than or equal to 0.7"):
            section = "corr"
            continue
        if section == "corr":
            if s.startswith(("Unconditional residuals", "Standardized")):
                section = ""
            elif s:
                f.correlations.append(" ".join(s.split()))
        m = re.match(r"(\d+) observations: from (\S+) to (\S+)", s)
        if m:
            f.nobs, f.first, f.last = int(m.group(1)), m.group(2), m.group(3)
        m = _STAT.match(l)
        if m and f.nobs is not None and not f.residuals:
            key = {"Mean": "mean", "Standard error of mean": "se_mean",
                   "Standard deviation": "sd", "Jarque-Bera": "jarque_bera"}.get(m.group(1))
            if key and getattr(f, key) is None:
                setattr(f, key, float(m.group(2)))
        if s.startswith("Standardized time series plot"):
            section = "resid"
            continue
        if s.startswith("Standardized time series histogram"):
            section = ""
        m = re.match(r"(Partial a|A)utocorrelation function \(p?acf bands = \+- (\d+\.\d+)\)", s)
        if m:
            section = "pacf" if m.group(1).startswith("P") else "acf"
            setattr(f, section + "_band", float(m.group(2)))
            continue
        if section == "resid":
            m = _RESID.match(l)
            if m:
                f.residuals.append((int(m.group(1)), m.group(2), float(m.group(3))))
        elif section in ("acf", "pacf"):
            m = _ACF.match(l)
            if m:
                getattr(f, section).append((int(m.group(1)), float(m.group(2))))
                if section == "acf" and m.group(3):
                    f.q.append((int(m.group(1)), float(m.group(3)), int(m.group(4))))
            elif s.startswith("|") or s.startswith("+--"):
                section = ""                # the tables that follow the pacf
    if f.logelf is None:
        raise ValueError(f"{path}: no likelihood (logelf) in it: not an .out of fue")
    return f


def _signed(v: float, d: int = 2) -> str:
    return f"{v:+.{d}f}"


def sheet_list(f: SheetFacts, name: str = "") -> list[str]:
    """The list of section 3 of the protocol for one model: what a reader
    will see in its sheet. Every line is a fact of the text output."""
    L = []
    est = [c for c in f.coefficients if c.se]
    weak = f.weak()
    L.append(f"coefficients: {len(est)} estimated"
             + (f"; {len(weak)} below twice their standard error:" if weak
                else "; none below twice its standard error"))
    for c in weak:
        L.append(f"  [{c.index}] {c.block}: {c.value:.6f} ({c.se:.6f}), t {c.t:+.2f}")
    several: dict[str, list[Coefficient]] = {}
    for c in f.coefficients:
        if c.block.startswith(("Omegas", "Deltas")):
            several.setdefault(c.block.split("variable")[1].strip(), []).append(c)
    for var, cs in several.items():
        if len(cs) > 1:
            L.append(f"deterministic variable {var}, {len(cs)} coefficients as the "
                     "text output prints them: "
                     + ", ".join(f"{c.value:+.6f} ({c.se:.6f})" if c.se
                                 else f"{c.value:+.6f} (fixed)" for c in cs))
    if f.sigma is not None:
        L.append(f"innovation standard deviation (sigma): {f.sigma:.6g}; "
                 f"standard errors: {f.hessian or 'not said'}")
    if f.nobs:
        L.append(f"residuals: {f.nobs}, from {f.first} to {f.last}; mean "
                 f"{f.mean:.6f} (standard error {f.se_mean:.6f}"
                 + (f", ratio {f.mean / f.se_mean:+.2f}" if f.se_mean else "")
                 + f"); standard deviation {f.sd:.6f}"
                 + (f"; Jarque-Bera {f.jarque_bera:.2f}" if f.jarque_bera is not None else ""))
    big = f.beyond(3.0)
    if not f.residuals:
        L.append("residuals beyond three standard deviations: NOT KNOWN, the "
                 "text output has no residual plot (fue wrote it without one)")
    elif big:
        L.append(f"residuals beyond three standard deviations: {len(big)}: "
                 + ", ".join(f"{d} ({_signed(z)})" for _, d, z in big))
    else:
        top = f.largest()
        L.append("residuals beyond three standard deviations: none"
                 + (f"; the largest is {top[1]} ({_signed(top[2])})" if top else ""))
    for which, label in (("acf", "acf"), ("pacf", "pacf")):
        rows, band = (f.acf, f.acf_band) if which == "acf" else (f.pacf, f.pacf_band)
        if not rows or band is None:
            continue
        out = f.out_of_band(which)
        top = max(rows, key=lambda r: abs(r[1]))
        L.append(f"{label} (bands +-{band:.3f}, {len(rows)} lags): "
                 + ("outside at " + ", ".join(f"lag {k} ({v:+.3f})" for k, v in out)
                    if out else f"none outside; the largest is lag {top[0]} ({top[1]:+.3f})"))
    if f.q:
        L.append("Q: " + "; ".join(f"at lag {k}, {df} d.f., {q:.2f}" for k, q, df in f.q))
    if f.correlations:
        L.append("correlations of 0.7 or more between estimates: "
                 + "; ".join(f.correlations))
    else:
        L.append("correlations of 0.7 or more between estimates: none")
    return ([f"sheet of {name} ({os.path.basename(f.path)}):"] if name else []) + \
        ["  " + l for l in L] if name else L
