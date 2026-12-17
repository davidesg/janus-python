"""The check of a case against its record: the sheets and the guion.

`case.check` reads the form of a draft. This module reads what the draft
SAYS of its models against what their sheets have (the text output of fue,
`sheetread`) and against the fields of the guion: the figures that follow
the name of a model, the residuals and the bars of the final model the
prose does not name, the sentences a sheet contradicts, the likelihood
ratios, and whether the record the case points to is there and is adopted.

Everything found is "to see", not an error proved: the attribution of a
figure to a model is by the last model named in the paragraph, and a
sentence may speak of another one. The analyst reads the line and decides.
"""
from __future__ import annotations

import itertools
import json
import os
import re

from . import sheetread

_MODEL = re.compile(r"\b[A-Z][A-Za-z0-9]*\.[0-9]+\b")
_MONTHS = ("January", "February", "March", "April", "May", "June", "July",
           "August", "September", "October", "November", "December")
_SENT = re.compile(r"(?<=[.;])\s+(?=[A-Z(\[])")
_PAIR = re.compile(r"(?<![\w/.+\-−])([-−]?\d+\.\d+)\s+\((\d+\.\d+)\)")
_RESID = re.compile(r"\b(\d{1,2}/\d{4})\s*\(([+\-−]\d+\.\d+)\)")
_QPAR = re.compile(r"\bQ\((\d+)\)\s*(?:=|is|of)\s*(\d+\.\d+)")
_QLAG = re.compile(r"\bQ at lag (\d+)(?:,\s*(\d+) d\.f\.,?)?\s*(?:=|is|,)\s*(\d+\.\d+)")
_LR = re.compile(r"(?:likelihood[- ]ratios?|\bLR\b)(?:\s+(?:statistic|test|of|is|=|statistics))*"
                 r"\s*((?:\d+\.\d+)(?:(?:,| and|, and)\s+\d+\.\d+)*)", re.I)


def _dec(s: str) -> int:
    return len(s.split(".")[1]) if "." in s else 0


def _same(text: str, value: float, scales=(1.0,)) -> bool:
    """Is `value` the number written as `text`, at the decimals it was
    written with? Half a unit of its last digit, and a little for a figure
    rounded twice."""
    v = abs(float(text.replace("−", "-")))
    tol = 0.5 * 10.0 ** -_dec(text) + 1e-9
    return any(abs(abs(value) * k - v) <= tol * 1.02 for k in scales)


def _date_said(date: str, prose: str) -> bool:
    """Is a date of the sheet (1/2023, or a year) named in the prose?"""
    if re.search(r"(?<![\d/])" + re.escape(date) + r"(?!\d)", prose):
        return True
    m = re.fullmatch(r"(\d{1,2})/(\d{4})", date)
    return bool(m and re.search(_MONTHS[int(m.group(1)) - 1] + r"(?: of)? "
                                + m.group(2), prose))


def _lags_said(text: str) -> set[int]:
    """The lags a text names: "lag 12", "lags 11 to 13", "lags 2, 4 and 36",
    "r14", "r(36)"."""
    out: set[int] = set()
    for m in re.finditer(r"\blags?\s+((?:\d+(?:\s*(?:,|and|to|-|–|or)\s*)*)+)", text):
        s = m.group(1)
        for a, b in re.findall(r"(\d+)\s*(?:to|-|–)\s*(\d+)", s):
            out.update(range(int(a), int(b) + 1))
        out.update(int(x) for x in re.findall(r"\d+", s))
    out.update(int(x) for x in re.findall(r"\br_?\(?\{?(\d+)\)?\}?", text))
    return out


def header(text: str) -> dict[str, str]:
    """The header block of a case: {label in lower case: value}."""
    out: dict[str, str] = {}
    for l in text.split("\n"):
        m = re.match(r"    ([A-Z][A-Za-z ]*?)\s{2,}(\S.*)$", l)
        if m:
            out.setdefault(m.group(1).strip().lower(), m.group(2).strip())
        elif out and l.strip() and not l.startswith("    "):
            break
    return out


def load_sheets(folder: str, named: list[str]) -> dict[str, sheetread.SheetFacts]:
    """{name of the model: the text output of its sheet}, of those that have one."""
    out = {}
    for n in named:
        p = os.path.join(folder, n.replace(".", "") + ".out")
        if os.path.isfile(p):
            try:
                out[n] = sheetread.read_out(p)
            except ValueError:
                pass
    return out


# ------------------------------------------------------------ the sheets

def against_sheets(prose: str, head: dict[str, str],
                   sheets: dict[str, sheetread.SheetFacts]) -> list[str]:
    out: list[str] = []
    paras = [" ".join(p.split()) for p in re.split(r"\n\s*\n", prose) if p.strip()]
    whole = " ".join(paras)

    # what the final model, and an alternative shown beside it, leave in
    # their sheet: every residual beyond three and every bar outside is named
    for label in ("final model", "alternative"):
        m = _MODEL.search(head.get(label, ""))
        f = sheets.get(m.group(0)) if m else None
        if not f:
            continue
        name = m.group(0)
        about = " ".join(p for p in paras if name in p) or whole
        for _, d, z in f.beyond(3.0):
            if not _date_said(d, whole):
                out.append(f"{name} ({label}): its sheet has a residual of {z:+.2f} "
                           f"in {d}, and the case does not name that date")
        said = _lags_said(about)
        hid = [(k, v) for k, v in f.out_of_band("acf") if k not in said]
        if hid:
            out.append(f"{name} ({label}): its sheet has acf values outside the "
                       f"bands (+-{f.acf_band:.3f}) at "
                       + ", ".join(f"lag {k} ({v:+.3f})" for k, v in hid)
                       + ", and no paragraph that names the model names "
                       + ("that lag" if len(hid) == 1 else "those lags"))
        if not f.residuals:
            out.append(f"{name} ({label}): its text output has no residual plot; "
                       "its residuals cannot be checked")

    # what each sentence says of the model it is about
    told: set[str] = set()
    for p in paras:
        cur = None
        here = [sheets[n] for n in dict.fromkeys(_MODEL.findall(p)) if n in sheets]
        for s in _SENT.split(p):
            names = _MODEL.findall(s)
            if names:
                cur = names[-1]
            f = sheets.get(cur) if cur else None
            if not f:
                continue
            short = s.strip()[:70]
            bars = f.out_of_band("acf")
            lags = _lags_said(s)
            if re.search(r"\b(within|inside) (the|its) bands?\b", s) and bars and \
                    not re.search(r"\bpacf\b|\bpartial\b", s) and \
                    (not lags or lags & {k for k, _ in bars}):
                out.append(f"\"within the bands\" of {cur}; its sheet has acf values "
                           "outside at " + ", ".join(f"lag {k} ({v:+.3f})" for k, v in bars)
                           + f": \"{short}\"")
            weak = f.weak()
            if re.search(r"\b(?<!not )(?<!are )(?<!is )all(?: of)?(?: the)?(?: [\w-]+){0,3} "
                         r"(?:are |remain |is )?(?:statistically )?significant\b",
                         s, re.I) and weak:
                out.append(f"\"all ... significant\" of {cur}; its sheet has "
                           f"{len(weak)} coefficient(s) below twice their standard "
                           f"error: \"{short}\"")
            if cur not in told and re.search(
                    r"no evidence of misspecification|\b(is|are|are both) adequate\b", s):
                hid = [k for k, _ in bars if k not in _lags_said(p)]
                big = [d for _, d, _z in f.beyond(3.0) if not _date_said(d, whole)]
                if hid or big:
                    told.add(cur)
                    out.append(
                        f"{cur} is given as adequate; its sheet has"
                        + (" acf values outside the bands at lag "
                           + ", ".join(map(str, hid)) if hid else "")
                        + (" and" if hid and big else "")
                        + (" residuals beyond three standard deviations in "
                           + ", ".join(big) if big else "")
                        + f", not named: \"{short}\"")
            # a figure is of SOME model named in the paragraph: "It" may be
            # another one than the last named, so all of them are tried
            for m in list(_QPAR.finditer(s)) + list(_QLAG.finditer(s)):
                k, v = int(m.group(1)), m.groups()[-1]
                if f.q and not any((k in (lag, df)) and _same(v, q)
                                   for g in [f] + here for lag, q, df in g.q):
                    out.append(f"{m.group(0)} of {cur}: its sheet has Q "
                               + "; ".join(f"{q:.2f} at lag {lag}, {df} d.f."
                                           for lag, q, df in f.q)
                               + ("; nor is it of another model named in the "
                                  "paragraph" if len(here) > 1 else ""))
            for m in (_RESID.finditer(s) if re.search(r"\bresiduals?\b", s) else ()):
                zs = [{d: v for _, d, v in g.standardized()}.get(m.group(1))
                      for g in [f] + here]
                z = zs[0]
                if any(x is not None and _same(m.group(2), x)
                       and (x < 0) == (m.group(2)[0] in "-−") for x in zs):
                    continue
                if z is None:
                    if f.residuals:
                        out.append(f"{m.group(0)} of {cur}: {m.group(1)} is not "
                                   "among the residuals of its sheet")
                else:
                    out.append(f"{m.group(0)} of {cur}: its sheet has {z:+.2f} "
                               f"in {m.group(1)}")
            for m in _PAIR.finditer(s):
                if re.search(r"\b(root|damping|period|modulus|frequency)\b[^,;(]*$",
                             s[:m.start()]):
                    continue                # of the factorisation: the guion's
                if not any(c.se and _same(m.group(1), c.value, (1.0, 100.0))
                           and _same(m.group(2), c.se, (1.0, 100.0))
                           for g in here for c in g.coefficients):
                    out.append(f"{m.group(0)}: no coefficient of the sheet of a "
                               "model named in its paragraph has that value and "
                               f"that standard error: \"{short}\"")
    return out


# ------------------------------------------------------------- the guion

def find_record(head: dict[str, str], case_path: str) -> tuple[dict[str, str], list[str]]:
    """({label: path of the guion}, what is wrong with the line "Record").
    The paths of the line are relative to some folder above the case."""
    out: dict[str, str] = {}
    bad: list[str] = []
    line = head.get("record", "")
    start = os.path.dirname(os.path.abspath(case_path)) if case_path else ""
    for k, part in enumerate(p.strip() for p in line.split(";") if p.strip()):
        m = re.match(r"(\S+)(?:\s+\((\w+)\))?", part)
        rel, label = m.group(1), m.group(2) or ("" if k == 0 else f"#{k + 1}")
        if label in out:
            bad.append(f"the header gives two guiones for {label or 'the record'}: "
                       "one guion per label")
            continue
        d, found = start, ""
        while d and not found:
            c = os.path.join(d, rel)
            if os.path.isfile(c):
                found = c
            up = os.path.dirname(d)
            d = "" if up == d else up
        if found:
            out[label] = found
        elif start:
            bad.append(f"the guion of the header is not found: {rel}")
    return out, bad


def _entries(path: str) -> list[dict]:
    try:
        with open(path, encoding="utf-8") as fh:
            return [e for e in json.load(fh)["entries"] if isinstance(e, dict)]
    except (OSError, ValueError, KeyError, TypeError):
        return []


def _stats(e: dict) -> dict:
    st = e.get("stats")
    return st if isinstance(st, dict) else {}


def against_record(text: str, prose: str, head: dict[str, str],
                   sheets: dict[str, sheetread.SheetFacts],
                   case_path: str = "") -> list[str]:
    guiones, out = find_record(head, case_path)
    entries = {label: _entries(p) for label, p in guiones.items()}

    # the final model is an entry of the guion, and adopted there
    key = re.search(r"^#+\s*Key to the\b.*$", text, re.M | re.I)
    final = _MODEL.search(head.get("final model", ""))
    if key and final and entries:
        row = re.search(r"^\s*" + re.escape(final.group(0))
                        + r"\s+(?:(G\d+)\s+)?entry\s+(\S+)", text[key.end():], re.M)
        if row:
            es = entries.get(row.group(1) or "") or next(iter(entries.values()))
            e = next((x for x in es if str(x.get("version")) == row.group(2)
                      or str(x.get("name")) == row.group(2)), None)
            if e is None:
                out.append(f"the final model {final.group(0)} is entry {row.group(2)} "
                           "by the key, and the guion has no such entry")
            elif str(e.get("status") or "") != "adopted":
                out.append(f"the final model {final.group(0)} is entry "
                           f"{e.get('version')} ({e.get('name')}) of the guion, whose "
                           f"status is \"{e.get('status') or 'none'}\": adopt it there")
    # the case is later than the last entry of its guion
    if case_path and os.path.isfile(case_path):
        import datetime
        written = datetime.datetime.fromtimestamp(os.path.getmtime(case_path))
        for label, es in entries.items():
            stamps = sorted(str(e.get("timestamp") or "") for e in es)
            try:
                last = datetime.datetime.fromisoformat(stamps[-1]) if stamps else None
            except ValueError:
                last = None
            if last and last > written:
                late = [e for e in es if str(e.get("timestamp") or "") > written.isoformat()]
                out.append((f"the guion {label or ''} has {len(late)} "
                            + ("entry" if len(late) == 1 else "entries")
                            + " later than the case ("
                            + ", ".join(f"{e.get('version')} {e.get('name')}" for e in late[:6])
                            + ("..." if len(late) > 6 else "")
                            + "): ask for the dossier again and see that the case "
                            "says what they say").replace("  ", " "))

    # every likelihood ratio is a test on record, or twice the difference of
    # the likelihoods of two models of the record on the same residuals
    known: list[float] = []
    for es in entries.values():
        for e in es:
            for r in e.get("contrastes") or []:
                if isinstance(r, dict) and isinstance(r.get("estadistico"), (int, float)):
                    known.append(float(r["estadistico"]))
        ll = [(float(_stats(e)["loglik"]), _stats(e).get("nobs")) for e in es
              if isinstance(_stats(e).get("loglik"), (int, float))]
        known += [2.0 * abs(a - b) for (a, na), (b, nb) in itertools.combinations(ll, 2)
                  if na == nb]
    ll = [(f.logelf, f.nobs) for f in sheets.values() if f.logelf is not None]
    known += [2.0 * abs(a - b) for (a, na), (b, nb) in itertools.combinations(ll, 2)
              if na == nb]
    if entries or len(ll) > 1:
        seen = set()
        for m in _LR.finditer(" ".join(prose.split())):
            for v in re.findall(r"\d+\.\d+", m.group(1)):
                if v not in seen and not any(_same(v, k) for k in known):
                    out.append(f"likelihood ratio {v}: it is not the statistic of a "
                               "test on record, nor twice the difference of the "
                               "likelihoods of two models of the record")
                seen.add(v)
    return out
