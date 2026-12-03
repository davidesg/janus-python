"""The case of a series: the written analysis, and what it is written from.

A service has a catalogue of models and, behind each model, the analysis
that led to it. Two layers of one whole:

- the GUION, the exhaustive record the analysis keeps: every model
  estimated, in order, with its decision, its reason and its files;
- the CASE, written at the end from the guion: the models that embody a
  decision, each with a name, and the argument from one to the next, so that
  a reader can redo and judge every decision.

The case is written by the assistant that made the analysis, following the
protocol (`protocol()`). janus writes none of its prose. It gives what the
writing needs: the dossier of the guion (`dossier`), the sheet of each named
model (`sheets`: the page fue draws, with the equation and the standard
error under each coefficient), and a check of the draft (`check`).

A sheet is drawn by fue from the `.pre` of the model. A `.pre` is an optimum
in a form that can be run again, so the numbers must not move: the
likelihood of the run is set against that of the `.out` on record next to
the `.pre`, and a sheet whose likelihood differs is refused.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from dataclasses import dataclass, field

#: where the protocol is, next to this file
_PROTOCOL = os.path.join(os.path.dirname(__file__), "case_protocol.md")
#: the likelihood of a `.pre` run again may differ from its record by this
LOGELF_TOL = 1e-4

#: a difficult case has up to this many words of prose (some slack over the
#: 2,000 of the protocol: the header and the key are not counted)
LONG = 2300

_NAME = re.compile(r"[A-Za-z][A-Za-z0-9]*\.[0-9]+\Z")


def protocol() -> str:
    """The protocol for writing up a case, as text."""
    with open(_PROTOCOL, encoding="utf-8") as fh:
        return fh.read()


# ---------------------------------------------------------------- the guion

@dataclass
class Step:
    """One entry of a guion."""
    n: int
    name: str
    kind: str                   # "model" when it has a file, else "decision"
    file: str = ""              # the stem of its .inp, if any
    decision: str = ""
    rationale: str = ""
    problems: str = ""
    status: str = ""
    stats: dict = field(default_factory=dict)
    parent: int | None = None   # the entry it comes from: the guion is a tree
    evidence: str = ""          # of a decision: the figures of its test
    alternatives: str = ""
    adopted: str = ""           # why it was adopted, or abandoned
    abandoned: str = ""
    then: str = ""              # what the guion says comes next
    figures: list[str] = field(default_factory=list)
    out: str = ""               # the .out of a model
    tests: list[dict] = field(default_factory=list)     # as art recorded them
    roots: list[dict] = field(default_factory=list)     # of its AR operator


#: the statistics of a model the dossier shows. The information criteria are
#: instruments of the analysis and stay in the guion: the case argues a
#: choice by diagnosis, overfitting and likelihood-ratio tests.
_STATS = ("nobs", "loglik", "sigma_a", "q_pass", "jb_pass", "jb_pvalue", "n_extreme")


def read_guion(path: str) -> tuple[str, list[Step]]:
    """(series, steps) of a guion of art (`guion.json`)."""
    try:
        with open(path, encoding="utf-8") as fh:
            g = json.load(fh)
        entries = g["entries"]
    except (OSError, ValueError, KeyError, TypeError) as e:
        raise ValueError(f"{path}: not a guion ({e})") from None
    steps = []
    for k, e in enumerate(entries, 1):
        if not isinstance(e, dict):
            raise ValueError(f"{path}: entry {k} is not an entry of a guion")
        inp = str(e.get("inp_path") or "")
        stem = os.path.splitext(os.path.basename(inp))[0]
        st = e.get("stats") or {}
        node = e.get("node") if isinstance(e.get("node"), dict) else {}
        figs = [str(f) for f in node.get("figuras") or []]
        if e.get("figure_path") and str(e["figure_path"]) not in figs:
            figs.append(str(e["figure_path"]))
        parent = e.get("parent")
        steps.append(Step(int(e.get("version", k)), str(e.get("name", "")),
                          "model" if stem else "decision", stem,
                          str(e.get("decision") or ""), str(e.get("rationale") or ""),
                          str(e.get("problems_found") or ""), str(e.get("status") or ""),
                          {s: st[s] for s in _STATS if s in st},
                          parent if isinstance(parent, int) else None,
                          str(node.get("evidencia") or ""),
                          str(node.get("alternativas") or ""),
                          str(e.get("why_adopted") or ""),
                          str(e.get("why_abandoned") or ""),
                          str(e.get("next_version") or ""), figs,
                          str(e.get("out_path") or ""),
                          [r for r in e.get("contrastes") or [] if isinstance(r, dict)],
                          [r for r in e.get("factorizacion") or []
                           if isinstance(r, dict)]))
    if not steps:
        raise ValueError(f"{path}: a guion with no entry")
    return str(g.get("series", "")), steps


def dossier(path: str) -> str:
    """The guion as the writer needs it: every entry in order, with its
    decision, its reason, what was found wrong, and the statistics of its
    model. Nothing is left out here: choosing which models get a name is the
    writer's first task (see the protocol)."""
    series, steps = read_guion(path)
    models = [s for s in steps if s.kind == "model"]
    L = [f"DOSSIER OF {series or '?'}: {len(steps)} entries of the guion, "
         f"{len(models)} of them models.",
         f"Guion: {os.path.abspath(path)} (the paths below are relative to its "
         "folder).",
         "Name the models that embody a decision; the others are checks, told "
         "in one sentence or left in the guion. Information criteria are not "
         "shown: they do not enter the case. The guion is a tree: `from` is "
         "the entry each one comes from, and two entries from the same one "
         "are alternatives, not successive steps. If its last entries send "
         "the analysis to ANOTHER guion (a new sample, a new folder), the "
         "case is of the series: read that one too.", ""]
    for s in steps:
        L.append(f"[{s.n}] {s.name}" + (f"  (file {s.file})" if s.file else "")
                 + (f"  from [{s.parent}]" if s.parent is not None else "")
                 + (f"  status: {s.status}" if s.status else ""))
        for label, text in (("decision", s.decision), ("reason", s.rationale),
                            ("evidence", s.evidence),
                            ("alternatives", s.alternatives),
                            ("found", s.problems), ("adopted", s.adopted),
                            ("abandoned", s.abandoned), ("then", s.then)):
            if text.strip():
                L.append(f"    {label}: " + " ".join(text.split()))
        for r in _last_run(s.tests):
            L.append("    test: " + _test(r))
        for r in _last_run(s.roots):
            L.append("    root: " + ", ".join(
                f"{k} {_num(r[k])}" for k in ("tipo", "modulo", "amortiguamiento",
                                             "se_amortiguamiento", "periodo",
                                             "se_periodo", "armonico")
                if r.get(k) is not None))
        if s.figures:
            L.append("    figures: " + ", ".join(s.figures))
        if s.out:
            L.append("    out: " + s.out)
        if s.stats:
            L.append("    " + ", ".join(
                f"{k} {v:.4f}" if isinstance(v, float) else f"{k} {v}"
                for k, v in s.stats.items()))
    return "\n".join(L)


def _num(v) -> str:
    return f"{v:.4g}" if isinstance(v, float) else str(v)


def _last_run(rows: list[dict]) -> list[dict]:
    """art appends every run of the tests to the entry; the case is written
    from the last one."""
    last = max((int(r.get("corrida") or 0) for r in rows), default=0)
    return [r for r in rows if int(r.get("corrida") or 0) == last]


def _test(r: dict) -> str:
    """One formal test as art recorded it: name, where, H0, statistic,
    critical value, verdict."""
    where = ", ".join(f"{k} {_num(r[k])}" for k in ("factor", "frecuencia")
                      if r.get(k) is not None)
    stat = (f"{r.get('nombre_estadistico') or 'statistic'} = "
            f"{_num(r['estadistico'])}" if r.get("estadistico") is not None
            else "no statistic")
    return (str(r.get("contraste", "?")) + (f" ({where})" if where else "")
            + (f"; H0: {r['hipotesis']}" if r.get("hipotesis") else "")
            + f"; {stat}"
            + (f", {_num(r['gl'])} d.f." if r.get("gl") is not None else "")
            + (f"; critical value (5%) {_num(r['critico'])}"
               if r.get("critico") is not None else "")
            + (f"; p = {_num(r['p_valor'])}" if r.get("p_valor") is not None else "")
            + (f"; {' '.join(str(r['veredicto']).split())}" if r.get("veredicto") else ""))


# --------------------------------------------------------------- the sheets

def find_fue(fue: str = "") -> str:
    """The program fue: the one given, $JANUS_FUE, or the one in the PATH."""
    cand = fue or os.environ.get("JANUS_FUE", "") or "fue"
    found = shutil.which(cand)
    if not found:
        raise ValueError(f"fue not found ({cand}): give its path, or set JANUS_FUE")
    return found


def _logelf(out: str) -> float:
    with open(out, encoding="utf-8", errors="replace") as fh:
        m = re.findall(r"^logelf:\s*(\S+)", fh.read(), re.M)
    if not m:
        raise ValueError(f"{out}: no likelihood (logelf) in it")
    return float(m[-1])


@dataclass
class Sheet:
    name: str                   # of the model in the case: "EAH.11"
    pre: str
    page: str                   # the page fue drew (PDF)
    image: str = ""             # the same as PNG, when pdftocairo is there
    logelf: float = 0.0
    record: float | None = None     # the likelihood on record; None: no .out


def sheet(name: str, pre: str, folder: str, fue: str = "") -> Sheet:
    """The sheet of one named model, drawn by fue from its `.pre`.

    name: of the model in the case, MNEMONIC.NUMBER ("EAH.11"); the files
    are written in `folder` under the name without its dot (EAH11.pdf, its
    image EAH11.png, and the EAH11.out of the run, where the diagnosis is).
    On the page the residuals are called A + that name, the coefficients of
    the deterministic part are in the scale of the model (in logarithms,
    0.0085 is 0.85 per cent) and the residuals are standardised with their
    own mean and standard deviation, not with sigma.
    The likelihood of the run is set against that of the `.out` next to the
    `.pre` (same name): if it has moved, the `.pre` is not the optimum on
    record and no sheet is given.
    """
    if not _NAME.match(name):
        raise ValueError(f"{name!r}: the name of a model is MNEMONIC.NUMBER (EAH.3)")
    if not os.path.isfile(pre):
        raise ValueError(f"{pre}: no such file")
    exe = find_fue(fue)
    stem = name.replace(".", "")
    os.makedirs(folder, exist_ok=True)
    for ext in (".inp", ".out", ".pre", ".pdf", ".png", ".tex", ".log"):
        old = os.path.join(folder, stem + ext)
        if os.path.exists(old):
            os.remove(old)
    shutil.copyfile(pre, os.path.join(folder, stem + ".inp"))
    r = subprocess.run([exe, stem], cwd=folder, capture_output=True, text=True,
                       errors="replace")
    with open(os.path.join(folder, stem + ".log"), "w", encoding="utf-8") as fh:
        fh.write(r.stdout + r.stderr)
    out, page = (os.path.join(folder, stem + x) for x in (".out", ".pdf"))
    if r.returncode != 0 or not os.path.exists(out):
        last = (r.stdout + r.stderr).strip().splitlines()[-1:] or [""]
        raise ValueError(f"{name}: fue ended with {r.returncode} ({last[0].strip()})")
    if not os.path.exists(page):
        raise ValueError(f"{name}: {exe} drew no page (fue 1.14 or later does)")
    s = Sheet(name, pre, page, logelf=_logelf(out))
    rec = os.path.splitext(pre)[0] + ".out"
    if os.path.isfile(rec):
        s.record = _logelf(rec)
        if abs(s.logelf - s.record) > LOGELF_TOL * max(1.0, abs(s.record)):
            raise ValueError(f"{name}: the likelihood of {pre} run again is "
                             f"{s.logelf:.6f}, and {s.record:.6f} on record "
                             f"({rec}): not the optimum on record, no sheet")
    conv = shutil.which("pdftocairo")
    if conv:
        base = os.path.join(folder, stem)
        if subprocess.run([conv, "-png", "-r", "170", "-singlefile", page, base],
                          capture_output=True).returncode == 0:
            s.image = base + ".png"
    for f in os.listdir(folder):                # the page, its image and the
        if (f.startswith(stem + ".") or f.startswith(stem + "_")    # .out stay
                or f == "A" + stem + ".eps") and \
                not f.endswith((".pdf", ".png", ".out")):
            os.remove(os.path.join(folder, f))
    return s


def sheets(models: dict[str, str], folder: str, fue: str = "") -> list[Sheet]:
    """The sheet of every named model: {name: its .pre}."""
    if not models:
        raise ValueError("no model named: give {name: path of its .pre}")
    return [sheet(n, p, folder, fue) for n, p in models.items()]


# ---------------------------------------------------------------- the check

#: what the prose of a case does not say (the protocol, sections 3 and 6)
_VOICE = [
    (r"(?<![\^_{])\b([Ww]e|[Oo]ur|us|I(?![(.,]))\b", "first person"),
    (r"\b(tried|noticed|realised|realized|turned out|surprisingly|"
     r"after several|attempts?|at first we|decided to)\b", "a verb of process"),
    (r"\b(AIC|BIC|Akaike|Schwarz|Hannan-Quinn|information criteri(?:on|a))\b",
     "an information criterion"),
    (r"\b(converge[ds]?|convergence|iterations?|starting values?|gradient)\b",
     "the computation"),
    (r"\b(art|fue|fuf|drtran|janus|Python|MCP)\b", "the name of a tool"),
    (r"\b(the best model|is correct|optimal|excellent|perfectly)\b",
     "a certainty the vocabulary does not have"),
]


def check(text: str, sheets_folder: str = "") -> list[str]:
    """What a draft of a case still lacks, by the protocol. An empty list:
    nothing found by this check, which reads the form and not the argument.

    sheets_folder: where the sheets are; with it, every model named in the
    draft must have its sheet there, and every sheet be named in the draft.
    """
    out = []
    keep, fenced = [], False
    for l in text.split("\n"):                  # the prose: no heading, no
        if l.lstrip().startswith("```"):        # block, no table, no image
            fenced = not fenced
        elif not fenced and not l.startswith(("    ", "#", "![", "|", "<")):
            keep.append(l)
    prose = "\n".join(keep)
    key = re.search(r"^#+\s*Key to the\b.*$", text, re.M | re.I)
    if key:                                     # the key names the files
        prose = "\n".join(l for l in prose.split("\n")
                          if l not in text[key.end():].split("\n"))
    for n, line in enumerate(prose.split("\n"), 1):
        for pat, what in _VOICE:
            flags = 0 if what in ("first person", "the name of a tool") else re.I
            for m in re.finditer(pat, line, flags):
                out.append(f"{what}: \"{m.group(0)}\" in \"{line.strip()[:70]}\"")
    if re.search(r"^(?:    |```)[\s\S]*?\(1 [−+-] [0-9.]+ ?B", text, re.M) and \
            re.search(r"^ +\([0-9.]+\)", text, re.M):
        out.append("an equation typed by hand: show the sheet of the model "
                   "instead (its image)")
    lines = text.split("\n")
    if any(re.match(r"\s*(\*\*|__)[^*_]+(\*\*|__)", l) for l in lines):
        out.append("a paragraph opens with a title in bold: plain paragraphs, "
                   "no lead-in titles")
    elif re.search(r"\*\*[^*]+\*\*", prose):
        out.append("bold in the prose: none")
    if key and any(l.startswith("|") for l in text[:key.start()].split("\n")):
        out.append("a table before the key: the header is a plain block and "
                   "the analysis has no tables")
    pl = prose.split("\n")                      # an item opens a paragraph
    if any(re.match(r"\s*([-*+]|\d{1,2}\.)\s+\S", l)
           and (k == 0 or not pl[k - 1].strip()) for k, l in enumerate(pl)):
        out.append("a list in the prose: paragraphs")
    words = len(prose.split())
    if words > LONG:
        out.append(f"{words} words of prose: a difficult case has up to "
                   f"{LONG}; cut the numbers that are not argument")
    for m in re.finditer(r"\[MISSING:[^\]]*\]", text):
        out.append("still missing: " + " ".join(m.group(0).split()))
    named = sorted(set(re.findall(r"\b[A-Z][A-Za-z0-9]*\.[0-9]+\b", prose)),
                   key=lambda s: (s.split(".")[0], int(s.split(".")[1])))
    if not named:
        out.append("no model is named (MNEMONIC.NUMBER)")
    if not key:
        out.append("no key from the named models to the entries of the guion "
                   "(a section \"Key to the record\")")
    if sheets_folder:
        have = {os.path.splitext(f)[0] for f in os.listdir(sheets_folder)
                if f.endswith(".pdf")} if os.path.isdir(sheets_folder) else set()
        want = {n.replace(".", ""): n for n in named}
        out += [f"{want[k]} is named and has no sheet" for k in sorted(set(want) - have)]
        out += [f"the sheet {k}.pdf is of no model named in the draft"
                for k in sorted(have - set(want))]
    return out
