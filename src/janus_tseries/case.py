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

A sheet is drawn by fue from the `.inp` of the model: the specification
with its starting values, estimated again as it was the first time. Not
from the `.pre`, which is the optimum: a search that starts at the optimum
may hardly iterate, and its variance matrix is then that of another run
(with the finite-difference Hessian the standard errors differ by a few
tenths of one per cent; they differ). The run is set against the `.out` on
record next to it: the likelihood must be the same, or the sheet is
refused, and the largest difference in the estimates and in their standard
errors is reported. Only when there is no `.inp` is the `.pre` used, and
the sheet says so.

The page is the one of fue C, and two programs draw it: the program fue
itself, and fue-python with pyfug (their ports of the equation and of the
page: the same page to the hundredth of a point). The program fue is the
one used. The ports are used when asked (`engine="python"`, $JANUS_SHEETS)
or when there is no program: they need no binary and leave the coefficients
of the sheet as data (NAME.json) next to it, but THEIR ESTIMATION IS
ANOTHER RUN: fue-python reaches the same estimates and likelihood and, in
models with weakly determined parameters, standard errors that are not
those of fue C (up to 40 % apart in one of the service). The difference
with the record is reported with each sheet.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from dataclasses import dataclass, field

from . import sheetread

#: where the protocol is, next to this file
_PROTOCOL = os.path.join(os.path.dirname(__file__), "case_protocol.md")
#: the likelihood of a `.pre` run again may differ from its record by this
LOGELF_TOL = 1e-4

#: the words of prose of a case (the header and the key are not counted): a
#: difficult one has up to LONG, and up to LIMIT with two samples or two
#: final representations
LONG = 2000
LIMIT = 2500

#: a paragraph tells one step: beyond this many numbers (dates and the names
#: of models apart) it carries some that are not argument
NUMBERS = 14
#: the labels of the header of a case, in order
HEADER = ("Series", "Source", "Frequency", "Purpose", "Sample", "Final model",
          "Difficulties", "Units", "Protocol", "Record")
#: the version of the protocol installed
VERSION = "2"
#: what marks a hole, however it is written inside its brackets
_MISSING = re.compile(r"\[[^\]\n]*\bMISSING\b[^\]]*\]", re.S)
#: the sentence of an external fact
_FACT = re.compile(r"\b(coincides? with|may reflect|might reflect|reflects? the|"
                   r"is attributed to|follows the|under the [A-Z])", re.I)
_NUMBER = re.compile(r"(?<![\w.])[-+−]?\d+(?:[.,]\d+)?(?![\w/])")
_NOT_ARGUMENT = re.compile(r"\b\d{1,2}/\d{4}\b|\b(?:19|20)\d{2}\b|"
                           r"\b[A-Z][A-Za-z0-9]*\.\d+\b|\[[^\]]*\]")

#: in an annual series a year is a date, whatever its century
_YEAR = re.compile(_NOT_ARGUMENT.pattern + r"|\b1[0-9]\d{2}\b")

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
    try:
        with open(path, encoding="utf-8") as fh:
            last = max((str(e.get("timestamp") or "") for e in json.load(fh)["entries"]
                        if isinstance(e, dict)), default="")
    except (OSError, ValueError, KeyError, TypeError):
        last = ""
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
         "case is of the series: read that one too.",
         "Under each model, `sheet:` is what a reader will see in its sheet, "
         "read from its text output: the coefficients below twice their "
         "standard error, the residuals beyond three standard deviations, the "
         "bars outside the bands, Q with its lag and its degrees of freedom. "
         "A paragraph about a model says nothing this list contradicts, and "
         "the paragraph of the final model accounts for every line of it.",
         "The dossier is of this moment"
         + (f": the last entry of the guion is of {last}" if last else "")
         + ". Ask for it again if the guion gets another entry.", ""]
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
            out = s.out if os.path.isabs(s.out) else os.path.join(
                os.path.dirname(os.path.abspath(path)), s.out)
            try:
                L += ["    sheet: " + l for l in
                      sheetread.sheet_list(sheetread.read_out(out))]
            except ValueError:
                L.append("    sheet: its text output is not read (" + s.out + ")")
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
    # (the expression of an f-string takes no backslash before Python 3.12)
    h0 = re.sub(r"^H[0₀]:\s*", "", str(r.get("hipotesis") or ""))
    return (str(r.get("contraste", "?")) + (f" ({where})" if where else "")
            + (f"; H0: {h0}" if h0 else "")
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


def page_engine(engine: str = "", fue: str = "") -> str:
    """Who draws the sheets: "c" (the program fue) or "python" (fue-python
    and pyfug). engine: the one asked for; $JANUS_SHEETS when empty; with
    neither, the program fue, and python only when there is no program and
    the ports are installed."""
    want = engine or os.environ.get("JANUS_SHEETS", "")
    if want not in ("", "python", "c"):
        raise ValueError(f"{want!r}: the engine of the sheets is python or c")
    if want == "c" or (not want and fue):
        return "c"
    if not want and shutil.which(os.environ.get("JANUS_FUE", "") or "fue"):
        return "c"
    try:
        import fue.page             # noqa: F401
        import pyfug.graphics.eqpage    # noqa: F401
    except ImportError as e:
        if want == "python":
            raise ValueError(f"the sheets in Python need fue 0.1.23 and pyfug "
                             f"2.2, or later ({e})") from e
        return "c"
    return "python"


def _python_page(folder: str, stem: str) -> None:
    """Estimate folder/stem.inp with fue-python and write its .out, its page
    (PDF and PNG) and the coefficients of the page (JSON)."""
    import warnings
    import fue as _fue
    from fue import page as _page
    base = os.path.join(folder, stem)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        model = _fue.load(base + ".inp")[1]
        model.fit()
        model.write_out(base + ".out", inp_name=stem + ".inp")
        _page.write_page(model, base, formats=("pdf", "png"), dpi=170)


def _logelf(out: str) -> float:
    with open(out, encoding="utf-8", errors="replace") as fh:
        m = re.findall(r"^logelf:\s*(\S+)", fh.read(), re.M)
    if not m:
        raise ValueError(f"{out}: no likelihood (logelf) in it")
    return float(m[-1])


def _estimates(out: str) -> list[tuple[float, float]]:
    """(estimate, standard error) of every parameter of a `.out` of fue."""
    with open(out, encoding="utf-8", errors="replace") as fh:
        return [(float(a), float(b)) for a, b in re.findall(
            r"^\s+(-?\d+\.\d+)\s+\(\s*(\d+\.\d+)\)\s+\[\s*\d+\]", fh.read(), re.M)]


@dataclass
class Sheet:
    name: str                   # of the model in the case: "EAH.11"
    pre: str                    # the file it was asked from
    page: str                   # the page fue drew (PDF)
    image: str = ""             # the same as PNG, when pdftocairo is there
    logelf: float = 0.0
    record: float | None = None     # the likelihood on record; None: no .out
    source: str = ""            # the file fue ran: the .inp, or the .pre
    engine: str = "c"           # who drew it: "python" or "c"
    data: str = ""              # the coefficients of the page (JSON): python
    gap: float | None = None    # largest difference of an estimate with the
    se_gap: float | None = None     # record, and of a standard error (relative)

    @property
    def from_optimum(self) -> bool:
        return self.source.endswith(".pre")


def sheet(name: str, pre: str, folder: str, fue: str = "",
          engine: str = "") -> Sheet:
    """The sheet of one named model, drawn by fue from its `.inp`.

    pre: the `.inp` of the model, or its `.pre`: the `.inp` of the same name
    next to it is the one run when it exists (see the module); the `.pre`
    only when there is none.

    name: of the model in the case, MNEMONIC.NUMBER ("EAH.11"); the files
    are written in `folder` under the name without its dot (EAH11.pdf, its
    image EAH11.png, and the EAH11.out of the run, where the diagnosis is).
    On the page the residuals are called A + that name, the coefficients of
    the deterministic part are in the scale of the model (in logarithms,
    0.0085 is 0.85 per cent) and the residuals are standardised with their
    own mean and standard deviation, not with sigma.
    The likelihood of the run is set against that of the `.out` next to it
    (same name): if it has moved, the run is not the estimation on record
    and no sheet is given.

    engine: who draws it, "c" or "python" (see `page_engine` and the
    module: in Python the estimation is another run). In Python the
    coefficients of the page are left next to it as data (EAH11.json).
    """
    if not _NAME.match(name):
        raise ValueError(f"{name!r}: the name of a model is MNEMONIC.NUMBER (EAH.3)")
    if not os.path.isfile(pre):
        raise ValueError(f"{pre}: no such file")
    engine = page_engine(engine, fue)
    exe = find_fue(fue) if engine == "c" else ""
    stem = name.replace(".", "")
    os.makedirs(folder, exist_ok=True)
    for ext in (".inp", ".out", ".pre", ".pdf", ".png", ".tex", ".log", ".json"):
        old = os.path.join(folder, stem + ext)
        if os.path.exists(old):
            os.remove(old)
    base = os.path.splitext(pre)[0]
    source = base + ".inp" if os.path.isfile(base + ".inp") else pre
    shutil.copyfile(source, os.path.join(folder, stem + ".inp"))
    out, page = (os.path.join(folder, stem + x) for x in (".out", ".pdf"))
    if engine == "python":
        try:
            _python_page(folder, stem)
        except Exception as e:              # of the estimation or the drawing
            raise ValueError(f"{name}: fue (Python) gave no sheet "
                             f"({type(e).__name__}: {e})") from e
    else:
        r = subprocess.run([exe, stem], cwd=folder, capture_output=True, text=True,
                           errors="replace", stdin=subprocess.DEVNULL)
        with open(os.path.join(folder, stem + ".log"), "w", encoding="utf-8") as fh:
            fh.write(r.stdout + r.stderr)
        if r.returncode != 0 or not os.path.exists(out):
            last = (r.stdout + r.stderr).strip().splitlines()[-1:] or [""]
            raise ValueError(f"{name}: fue ended with {r.returncode} ({last[0].strip()})")
        if not os.path.exists(page):
            raise ValueError(f"{name}: {exe} drew no page (fue 1.14 or later does)")
    s = Sheet(name, pre, page, logelf=_logelf(out), source=source, engine=engine)
    rec = base + ".out"
    if os.path.isfile(rec):
        s.record = _logelf(rec)
        if abs(s.logelf - s.record) > LOGELF_TOL * max(1.0, abs(s.record)):
            raise ValueError(f"{name}: the likelihood of {source} run again is "
                             f"{s.logelf:.6f}, and {s.record:.6f} on record "
                             f"({rec}): not the optimum on record, no sheet")
        a, b = _estimates(rec), _estimates(out)
        if a and len(a) == len(b):
            s.gap = max(abs(x[0] - y[0]) for x, y in zip(a, b))
            s.se_gap = max((abs(x[1] - y[1]) / x[1] for x, y in zip(a, b) if x[1] > 0),
                           default=0.0)
    if engine == "python":
        s.image, s.data = (os.path.join(folder, stem + x) for x in (".png", ".json"))
    conv = shutil.which("pdftocairo") if engine == "c" else None
    if conv:
        base = os.path.join(folder, stem)
        if subprocess.run([conv, "-png", "-r", "170", "-singlefile", page, base],
                          capture_output=True, stdin=subprocess.DEVNULL).returncode == 0:
            s.image = base + ".png"
    for f in os.listdir(folder):                # the page, its image and the
        if (f.startswith(stem + ".") or f.startswith(stem + "_")    # .out stay
                or f == "A" + stem + ".eps") and \
                not f.endswith((".pdf", ".png", ".out", ".json")):
            os.remove(os.path.join(folder, f))
    return s


def sheets(models: dict[str, str], folder: str, fue: str = "",
           engine: str = "") -> list[Sheet]:
    """The sheet of every named model: {name: its .pre}."""
    if not models:
        raise ValueError("no model named: give {name: path of its .pre}")
    return [sheet(n, p, folder, fue, engine) for n, p in models.items()]


# ----------------------------------------------------------------- the page

#: the folder of the cases inside a site, and that of the sheets next to a case
CASES, SHEETS = "cases", "sheets"

_PAGE_CSS = """
img { width: 100%; background: #fff; border: 1px solid var(--rule); }
dl.head { display: grid; grid-template-columns: max-content 1fr; gap: .15rem 1.2rem;
          font-size: .92rem; margin: 1rem 0 1.4rem; padding: .7rem .9rem;
          border-left: 4px solid var(--rule); }
dl.head dt { margin: 0; font-weight: 600; font-family: system-ui, sans-serif;
             font-size: .8rem; letter-spacing: .04em; text-transform: uppercase;
             color: var(--soft); padding-top: .15rem; }
dl.head dd { margin: 0; }
.miss { background: var(--signal-bg); color: var(--signal);
        font: .82rem ui-monospace, Menlo, Consolas, monospace; }
main.case { max-width: 48rem; }
"""


def _blocks(text: str) -> list[tuple[str, object]]:
    """The few forms a case has: ("h1"|"h2"|"p"|"pre"|"img", content)."""
    L, out, i = text.split("\n"), [], 0
    while i < len(L):
        l = L[i]
        if l.startswith("# "):
            out.append(("h1", l[2:].strip())); i += 1
        elif l.startswith("## "):
            out.append(("h2", l[3:].strip())); i += 1
        elif l.startswith("!["):
            m = re.match(r"!\[(.*?)\]\((.*?)\)", l)
            if m:
                out.append(("img", (m.group(1), m.group(2))))
            i += 1
        elif l.startswith("    "):
            b = []
            while i < len(L) and (L[i].startswith("    ") or (
                    not L[i].strip() and i + 1 < len(L)
                    and L[i + 1].startswith("    "))):
                b.append(L[i][4:]); i += 1
            out.append(("pre", "\n".join(b)))
        elif not l.strip():
            i += 1
        else:
            b = []
            while i < len(L) and L[i].strip() and \
                    not L[i].startswith(("#", "    ", "![")):
                b.append(L[i]); i += 1
            out.append(("p", " ".join(b)))
    return out


def _head(block: str) -> list[tuple[str, str]]:
    """The header of a case: `Label   value` lines, a value going on in the
    lines that begin further in."""
    rows: list[list[str]] = []
    for l in block.split("\n"):
        m = re.match(r"(\S(?:.*?\S)?)\s{2,}(\S.*)$", l)
        if m and not l.startswith(" "):
            rows.append([m.group(1), m.group(2).strip()])
        elif rows and l.strip():
            rows[-1][1] += " " + l.strip()
    return [(a, b) for a, b in rows]


def html(md: str, sheets: str = "") -> str:
    """The case in the file `md` as one page of HTML, in the style of the
    bulletin. sheets: the folder its images are in, as seen from the page;
    the one written in the case when empty.

    The page ends with the sheets of every named model, folded, taken from
    the folder `sheets` next to the case: a section "Sheets" written by hand
    in the case is left out.
    """
    from html import escape as e
    from . import page as _page
    with open(md, encoding="utf-8") as fh:
        text = fh.read()
    cut = re.search(r"^##\s*Sheets\b.*$", text, re.M)
    if cut:
        text = text[:cut.start()]
    here = os.path.join(os.path.dirname(os.path.abspath(md)), SHEETS)

    def inl(t: str) -> str:
        return re.sub(r"\[(MISSING:[^\]]*)\]", r'<span class="miss">[\1]</span>',
                      e(t, quote=False))

    def src(ref: str) -> str:
        return (sheets.rstrip("/") + "/" + os.path.basename(ref)) if sheets else ref

    B, title, first = [], os.path.basename(md), True
    for kind, c in _blocks(text):
        if kind == "h1":
            title = c
            B.append(f"<h1>{inl(c)}</h1>")
        elif kind == "h2":
            B.append(f"<h2>{inl(c)}</h2>")
        elif kind == "p":
            B.append(f"<p>{inl(c)}</p>")
        elif kind == "img":
            alt, ref = c
            B.append(f'<p><a href="{e(src(ref)[:-4] + ".pdf", quote=True)}">'
                     f'<img src="{e(src(ref), quote=True)}" alt="{e(alt, quote=True)}">'
                     "</a></p>")
        elif first and _head(c):
            B.append('<dl class="head">' + "".join(
                f"<dt>{inl(a)}</dt><dd>{inl(b)}</dd>" for a, b in _head(c)) + "</dl>")
        else:
            B.append(f"<pre>{e(c, quote=False)}</pre>")
        if kind == "pre":
            first = False
    names = sorted((f[:-4] for f in os.listdir(here) if f.endswith(".png")),
                   key=lambda s: (re.sub(r"\d+$", "", s),
                                  int((re.search(r"\d+$", s) or [0])[0]))
                   ) if os.path.isdir(here) else []
    if names:
        B.append("<h2>Sheets</h2>")
        for n in names:
            ref = src(SHEETS + "/" + n + ".png")
            dotted = re.sub(r"(\d+)$", r".\1", n)          # ESH8 -> ESH.8
            B += ["<details>", f"<summary>{e(dotted)}</summary>",
                  f'<a href="{e(ref[:-4] + ".pdf", quote=True)}"><img src="'
                  f'{e(ref, quote=True)}" alt="Sheet of {e(n)}"></a>', "</details>"]
    doc = _page._doc(title, B)
    return doc.replace("</style>", _PAGE_CSS + "</style>", 1).replace(
        "<main>", '<main class="case">', 1)


def write_page(md: str, folder: str) -> str:
    """Write the page of a case in `folder` (the `cases` of a site), with its
    sheets in a folder of its own next to it; the path of the page.

    case/EA_HICP.md and case/sheets/  ->  FOLDER/EA_HICP.html and
    FOLDER/EA_HICP/ (the images and the PDF of each sheet).
    """
    if not os.path.isfile(md):
        raise ValueError(f"{md}: no such case")
    stem = os.path.splitext(os.path.basename(md))[0]
    here = os.path.join(os.path.dirname(os.path.abspath(md)), SHEETS)
    os.makedirs(folder, exist_ok=True)
    if os.path.isdir(here):
        dest = os.path.join(folder, stem)
        os.makedirs(dest, exist_ok=True)
        for f in sorted(os.listdir(here)):
            if f.endswith((".png", ".pdf")):
                shutil.copyfile(os.path.join(here, f), os.path.join(dest, f))
    out = os.path.join(folder, stem + ".html")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(html(md, stem))
    return out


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


def difficulties() -> list[str]:
    """The closed list of difficulties, as the protocol installed has it."""
    m = re.search(r"from a closed list[^\n]*\n(?:[^\n]+\n)*?\n((?:    \S.*\n)+)",
                  protocol())
    return [w.strip() for w in m.group(1).replace("\n", " ").split(",")
            if w.strip()] if m else []


def check(text: str, sheets_folder: str = "", case_path: str = "") -> list[str]:
    """What a draft of a case still lacks, by the protocol. An empty list:
    nothing found by this check, which reads the form and not the argument.

    sheets_folder: where the sheets are; with it, every model named in the
    draft must have its sheet there, every sheet be named in the draft, and
    what the draft says of each model is read against its sheet (`casefacts`).
    case_path: the file of the draft; with it the guion of its header is
    found and read: the final model adopted there, the likelihood ratios.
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
                          if not l.strip() or l not in text[key.end():].split("\n"))
    for n, line in enumerate(re.sub(r"\[[^\]]*\]", "", prose).split("\n"), 1):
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
    from . import casefacts
    hd = casefacts.header(text)
    two = ";" in hd.get("samples", hd.get("sample", "")) or "alternative" in hd
    top = LIMIT if two else LONG
    if words > top:
        out.append(f"{words} words of prose: a difficult case has up to {LONG}"
                   + (f", and up to {LIMIT} with two samples or two final "
                      "representations, as this one" if two else
                      f" ({LIMIT} only with two samples or two final "
                      "representations)")
                   + "; cut the numbers that are not argument")
    paras = [" ".join(p.split()) for p in re.split(r"\n\s*\n", prose) if p.strip()]
    annual = hd.get("frequency", "").lower().startswith("annual")
    for p in paras:
        if _FACT.search(p) and not re.search(r"\[source[^\]:]*:[^\]]+\]", p) \
                and not _MISSING.search(p):
            out.append("an external fact with neither [source: ...] nor "
                       f"[MISSING: source]: \"{p[:70]}\"")
        n = len(_NUMBER.findall((_YEAR if annual else _NOT_ARGUMENT).sub(" ", p)))
        if n > NUMBERS:
            out.append(f"{n} numbers in one paragraph (more than {NUMBERS}): "
                       f"\"{p[:70]}\"")
        if re.search(r"\binfluential\b", p, re.I) and not re.search(
                r"standard errors?\b|\bnot influential\b|\bis not rejected\b|"
                r"\bis rejected\b", p, re.I):
            out.append("\"influential\" without the parameter or the test that "
                       f"moves: \"{p[:70]}\"")
        w = re.search(r"\b(witness|goes to the boundary|the ladder|rung)\b", p, re.I)
        if w:
            out.append(f"a word of the workshop (\"{w.group(0)}\"): say what was "
                       "estimated and tested")
    purpose = hd.get("purpose", "").lower()
    fc = re.search(r"^##\s*Forecasting", text, re.M | re.I)
    ho = re.search(r"^##\s*Handover to the system", text, re.M | re.I)
    if fc and not re.search(r"\bwhat to watch\b|\bto watch\b", text, re.I):
        out.append("the section on forecasting does not say what to watch")
    if "forecast" in purpose and not fc:
        out.append("the purpose is forecasting and there is no section "
                   "\"Forecasting\"")
    if "system" in purpose and not ho:
        out.append("the purpose is a system and there is no section "
                   "\"Handover to the system\"")
    if (ho or (purpose and purpose != "x" and "forecast" not in purpose)) and \
            not re.search(r"\breopens?\b", text, re.I):
        out.append("the case does not say what reopens it")
    for m in re.finditer(r"\bQ\(\d+\)", prose):
        out.append(f"{m.group(0)}: Q is written with its lag and its degrees of "
                   "freedom (\"Q at lag 39, 33 d.f., is 37.5\")")
        break
    pv = hd.get("protocol", "")
    if pv and pv.split()[0] != VERSION:
        out.append(f"the header says protocol {pv.split()[0]}; the protocol "
                   f"installed is version {VERSION}")
    blocks = _blocks(text)
    head = next((c for k, c in blocks if k == "pre"), "")
    have = {a.lower() for a, _ in _head(head)}
    lack = [h for h in HEADER if not any(a.startswith(h.lower()) for a in have)]
    if lack:
        out.append("the header lacks: " + ", ".join(lack))
    closed = difficulties()
    said = [w.strip() for w in hd.get("difficulties", "").split(",") if w.strip()]
    odd = [w for w in said if closed and w not in closed
           and not w.startswith("proposed:") and w.lower() != "none"]
    if len(said) > 3:
        out.append(f"{len(said)} difficulties in the header: at most three, "
                   "those that organise the case")
    if odd:
        out.append("difficulties that are not in the closed list of the "
                   "protocol (write \"proposed: name\"): " + ", ".join(odd))
    closing = re.search(r"^##\s*The series\s*$([\s\S]*?)(?=^##\s|\Z)", text, re.M)
    if closing:
        c = closing.group(1)
        if "forecast" in hd.get("purpose", "").lower() and \
                not re.search(r"\bforecast", c, re.I):
            out.append("the closing (\"The series\") does not say what the model "
                       "implies for the forecasts")
        if not re.search(r"\bdefects?\b|\bremains?\b|\bnot examined\b", c, re.I):
            out.append("the closing (\"The series\") has no paragraph of the "
                       "defects that remain (or that none does)")
    for m in _MISSING.finditer(text):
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
        if os.path.isdir(sheets_folder):
            facts = casefacts.load_sheets(sheets_folder, named)
            out += casefacts.against_sheets(prose, hd, facts)
            out += casefacts.against_record(text, prose, hd, facts, case_path)
    return out
