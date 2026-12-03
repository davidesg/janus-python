"""The bulletin of a service as a page of HTML, and the keys to read it.

The same bulletin `Service.bulletin` writes as text: the signals first, then
chapter by chapter the tracking of the last datum, the summary table and what
is declared of each series. Each series opens onto its FORECAST REPORT, as
the engine wrote it, and links to the page the engine drew for it when the
registry says where it is (`page`). janus draws no page of a series and
computes no forecast.

The page stands alone: one file, its style inside, no script, nothing fetched.
`keys()` is the other page: what each column means, for a reader who is not a
specialist.
"""
from __future__ import annotations

import math
import os
import re
from html import escape as _e

from .summary import P_MAX, P_MIN
from .tracking import BAND, FLAGS

#: the name of the page of keys, next to the bulletin
KEYS = "keys.html"

_CSS = """
:root { --ink: #1c1c1c; --soft: #5f5f5f; --rule: #c9c9c9; --paper: #fdfdfb;
        --shade: #ececE6; --signal: #a11a1a; --signal-bg: #fbeaea; --link: #1b4f8f; }
@media (prefers-color-scheme: dark) {
  :root { --ink: #e6e6e6; --soft: #a3a3a3; --rule: #4a4a4a; --paper: #17181a;
          --shade: #2a2c30; --signal: #ff8f8f; --signal-bg: #3a2022; --link: #8fbcf5; }
}
* { box-sizing: border-box; }
body { margin: 0; padding: 24px 16px 48px; background: var(--paper); color: var(--ink);
       font: 16px/1.5 Georgia, "Times New Roman", serif; }
main { max-width: 60rem; margin: 0 auto; }
h1 { font-size: 1.7rem; line-height: 1.2; margin: 0 0 .2rem; }
h2 { font-size: 1.25rem; margin: 2.4rem 0 .4rem; padding-top: .6rem;
     border-top: 2px solid var(--ink); }
h3 { font-size: .8rem; letter-spacing: .08em; text-transform: uppercase;
     color: var(--soft); margin: 1.4rem 0 .2rem; font-family: system-ui, sans-serif; }
p { margin: .4rem 0; }
a { color: var(--link); }
.origin { color: var(--soft); margin: 0 0 1rem; }
.note { color: var(--soft); font-size: .9rem; }
.box { border-left: 4px solid var(--rule); padding: .5rem .9rem; margin: 1rem 0; }
.box.signal { border-color: var(--signal); background: var(--signal-bg); }
.box h3 { margin-top: 0; color: inherit; }
.box ul { margin: .2rem 0; padding-left: 1.2rem; }
.wrap { overflow-x: auto; }
table { border-collapse: collapse; margin: .3rem 0 .6rem;
        font: .88rem/1.35 ui-monospace, Menlo, Consolas, monospace; }
th, td { padding: .22rem .7rem; text-align: right; white-space: nowrap; }
th { border-bottom: 1px solid var(--ink); font-weight: 600; }
tbody tr + tr td { border-top: 1px solid var(--rule); }
th:first-child, td:first-child, td.text, th.text { text-align: left; }
td.text { white-space: normal; font-family: Georgia, serif; }
td.fc { background: var(--shade); }
tr.signal td { background: var(--signal-bg); }
tr.signal td.z { color: var(--signal); font-weight: 700; }
tr.adv td { font-style: italic; }
details { margin: .25rem 0; }
summary { cursor: pointer; }
pre { font: .78rem/1.3 ui-monospace, Menlo, Consolas, monospace; overflow-x: auto;
      margin: .4rem 0 .8rem; }
dl { margin: .6rem 0; }
dt { font-weight: 700; margin-top: .9rem; }
dd { margin: .1rem 0 0; }
footer { margin-top: 3rem; padding-top: .6rem; border-top: 1px solid var(--rule);
         color: var(--soft); font-size: .88rem; }
@media print { body { padding: 0; } details > pre { display: block; } }
"""


def _doc(title: str, body: list[str]) -> str:
    return "\n".join(
        ["<!DOCTYPE html>", '<html lang="en">', "<head>", '<meta charset="utf-8">',
         '<meta name="viewport" content="width=device-width, initial-scale=1">',
         f"<title>{_e(title)}</title>", f"<style>{_CSS}</style>", "</head>", "<body>",
         "<main>"] + body + ["</main>", "</body>", "</html>", ""])


def _anchor(chapter: int, series: str) -> str:
    return f"s{chapter}-" + re.sub(r"[^A-Za-z0-9_-]", "_", series)


def _href(page: str, registry: str, folder: str) -> str:
    """Where the engine's page of a series is, as seen from the bulletin."""
    if "://" in page:
        return page
    here = os.path.dirname(os.path.abspath(registry)) if registry else os.getcwd()
    return os.path.relpath(os.path.join(here, page),
                           os.path.abspath(folder or here)).replace(os.sep, "/")


def _case_href(case: str) -> str:
    """The page of a case, as seen from a bulletin of the same site."""
    from .case import CASES
    return CASES + "/" + os.path.splitext(os.path.basename(case))[0] + ".html"


def bulletin(svc, band: float = BAND, folder: str = "") -> str:
    """The bulletin of `svc` (a `Service`) as one page of HTML.

    folder: where the page will be written; the links to the engines' pages
    (`page` in the registry, relative to it) are made relative to this folder.
    The registry's own folder when empty.
    """
    n = sum(len(c.entries) for c in svc.chapters)
    B = [f"<h1>{_e(svc.name)}</h1>"]
    if svc.period:
        B.append(f'<p class="origin">Forecast origin: {_e(svc.period)}</p>')
        if svc.missing:
            B += ['<div class="box">', "<h3>Partial bulletin</h3>",
                  f"<p>{n} of {n + len(svc.missing)} series have their figure of "
                  f"{_e(svc.period)}. Still to come:</p>", "<ul>"]
            B += [f"<li>{_e(ch)}: {_e(name)} ("
                  + (f"on record up to {_e(last)}" if last else "nothing on record")
                  + ")</li>" for ch, name, last in svc.missing]
            B += ["</ul>", "</div>"]
    else:
        o = svc.origins()
        B.append('<p class="origin">Forecast origin: '
                 + (_e(o[0]) if len(o) == 1 else _e(", ".join(o))
                    + " (the series do NOT share one origin)")
                 + (f" {_e(svc.edition)}" if svc.edition and len(o) == 1 else "")
                 + "</p>")
        if svc.edition:
            from .archive import _stem
            k = sum(bool(e.flag) for c in svc.chapters for e in c.entries)
            B += ['<div class="box">', "<h3>Provisional edition</h3>",
                  f"<p>The last figure of {k} series is not final (a letter next "
                  "to its date: " + ", ".join(f"{f}, {s}" for f, s in FLAGS.items())
                  + "). The definitive edition follows with the final figure; "
                  f'the last one is that of <a href="{_stem(svc.definitive)}.html">'
                  f"{_e(svc.definitive)}</a>.</p>", "</div>"]

    where = {(c.title, e.name): _anchor(i, e.series)
             for i, c in enumerate(svc.chapters) for e in c.entries}
    s = svc.signals(band)
    B += [f'<div class="box{" signal" if s else ""}">',
          f"<h3>Signals: {len(s)} last {'datum' if len(s) == 1 else 'data'} "
          f"beyond {band:g} SD</h3>"]
    if s:
        B += ["<ul>"] + [f'<li>{_e(ch)}: <a href="#{where[ch, name]}">{_e(name)}</a> '
                         f"({z:+.1f} SD)</li>" for ch, name, z in s] + ["</ul>"]
    else:
        B.append("<p>Every last datum is within its band.</p>")
    B.append("</div>")
    a = svc.advances()
    if a:
        k = sum(abs(z) > band for *_, z in a)
        B += [f'<div class="box{" signal" if k else ""}">',
              f"<h3>Advance figures: {len(a)} not final, {k} beyond {band:g} SD</h3>",
              "<p>Each against the forecast made one period before it. "
              "The forecasts made from them are in the provisional edition.</p>",
              "<ul>"]
        B += [f'<li>{_e(ch)}: <a href="#{where[ch, name]}">{_e(name)}</a>, '
              f"{_e(d)} {_e(f)} ({z:+.1f} SD)</li>" for ch, name, d, f, z in a]
        B += ["</ul>", "</div>"]
    u = svc.uncalibrated(band)
    if u:
        B += ['<div class="box">',
              f"<h3>Too many data beyond {band:g} SD: {len(u)} series</h3>",
              "<p>More than their model announces: an episode to intervene or a "
              "re-estimation pending; meanwhile bands and P+ say less than they "
              "claim.</p>", "<ul>"]
        B += [f'<li>{_e(ch)}: <a href="#{where[ch, name]}">{_e(name)}</a> '
              f"({k} of {m})</li>" for ch, name, k, m in u] + ["</ul>", "</div>"]

    for i, c in enumerate(svc.chapters):
        B.append(f"<h2>{_e(c.title)}</h2>")
        B += _tracking(c.tracking(band), band)
        B += _summary(c.summary())
        B.append("<h3>The series</h3>")
        for e in c.entries:
            decl = " · ".join(x for x in (e.unit, e.source) if x)
            link = (f' · <a href="{_e(_href(e.page, svc.path, folder), quote=True)}">'
                    "page of the series</a>" if e.page else "")
            if e.case:
                link += (f' · <a href="{_e(_case_href(e.case), quote=True)}">'
                         "its analysis</a>")
            B += [f'<details id="{_anchor(i, e.series)}">',
                  f"<summary><strong>{_e(e.name)}</strong>"
                  + (f" — {_e(decl)}" if decl else "") + link + "</summary>",
                  f"<pre>{_e(e.report.text.rstrip())}</pre>", "</details>"]
    B += ["<footer>",
          f'<p><a href="{KEYS}">How to read this bulletin</a>. The forecasts and '
          "their standard deviations are those of each series' model, read from "
          "its forecast report; nothing is recomputed here.</p>", "</footer>"]
    return _doc(svc.name + (f", {svc.period}" if svc.period else ""), B)


def _tracking(k, band: float) -> list[str]:
    L = ["<h3>Tracking: the last datum against its forecast</h3>",
         '<div class="wrap">', "<table>", "<thead><tr><th>Series</th><th>Date</th>"
         "<th>ERR</th><th>SD</th><th>ERR/SD</th>"
         f'<th class="text">Beyond {band:g} SD before it</th></tr></thead>', "<tbody>"]
    for t in k.tracks:
        d = t.last
        before = [x for x in t.data[:-1] if x.abnormal(band)]
        L.append(f'<tr{" class=signal" if d.abnormal(band) else ""}>'
                 f"<td>{_e(t.title or t.series)}</td><td>{_e(d.date)}"
                 + (f" {_e(t.flag)}" if t.flag else "") + "</td>"
                 f"<td>{d.err:.4f}</td><td>{t.sd:.4f}</td>"
                 f'<td class="z">{d.z:+.2f}</td><td class="text">'
                 f"{len(before)} of {len(t.data) - 1}"
                 + "".join(f"; {_e(x.date)} ({x.z:+.1f})" for x in before)
                 + "</td></tr>")
        for a in t.advance:
            L.append(f'<tr class="adv{" signal" if a.abnormal(band) else ""}">'
                     f"<td></td><td>{_e(a.date)} {_e(a.flag)}</td>"
                     f"<td>{a.err:.4f}</td><td>{t.sd:.4f}</td>"
                     f'<td class="z">{a.z:+.2f}</td><td class="text">'
                     f"advance figure ({_e(a.status)}), not final</td></tr>")
    L += ["</tbody>", "</table>", "</div>"]
    if any(t.advance or t.flag for t in k.tracks):
        L.append('<p class="note">A letter next to a date marks a figure that is '
                 "not final: " + ", ".join(f"{f}, {s}" for f, s in FLAGS.items())
                 + ".</p>")
    p = math.erfc(band / math.sqrt(2.0))
    for t in k.uncalibrated():
        a, m = len(t.abnormal(band)), len(t.data)
        L.append(f'<p class="note">{_e(t.title or t.series)} has {a} of {m} data '
                 f"beyond {band:g} SD, where its model announces {m * p:.1f} ("
                 + ", ".join(f"{y}: {x} of {z}" for y, x, z in t.by_year(band)) + ").</p>")
    return L


def _summary(s) -> list[str]:
    years = sorted({e.year for r in s.rows
                    for e in ([r.last] if r.last else []) + r.ahead})
    L = ["<h3>Summary: variation over one year at each end of year</h3>",
         '<div class="wrap">', "<table>", "<thead><tr><th>Series</th><th>Origin</th>"
         + "".join(f"<th>{y}</th>" for y in years)
         + '<th>P+</th><th class="text">Comments</th></tr></thead>', "<tbody>"]
    for r in s.rows:
        cells = []
        for y in years:
            e = next((e for e in ([r.last] if r.last else []) + r.ahead
                      if e.year == y), None)
            if e is None:
                cells.append("<td>-</td>")
            elif e.sd is None:
                cells.append(f"<td>{e.value:.2f}</td>")
            else:
                cells.append(f'<td class="fc">{e.value:.2f} ({e.sd:.2f})</td>')
        L.append(f"<tr><td>{_e(r.title or r.series)}</td><td>{_e(r.origin.strip())}"
                 + (f" {_e(r.flag)}" if r.flag else "") + "</td>"
                 + "".join(cells)
                 + f"<td>{r.p_plus if r.p_plus is not None else '-'}</td>"
                 f'<td class="text">{_e(r.comments)}</td></tr>')
    L += ["</tbody>", "</table>", "</div>",
          '<p class="note">Shaded: forecasts, with their standard deviation in '
          "brackets. P+: probability (%) that the first forecast end of year "
          "comes out above the last observed one.</p>"]
    return L


def keys(band: float = BAND, index: str = "") -> str:
    """The page of keys: what each figure of the bulletin means.

    index: the name of the bulletin's page, to link back to it.
    """
    p = 100.0 * math.erfc(band / math.sqrt(2.0))
    B = ["<h1>How to read the bulletin</h1>",
         '<p class="origin">The bulletin answers two questions, in this order: '
         "what has just happened, and what is expected to happen.</p>", "<dl>",
         "<dt>Forecast origin</dt>",
         "<dd>The date of the last figure used. Everything dated after it is a "
         "forecast made without knowing more than that.</dd>",
         "<dt>Date</dt>",
         "<dd>Period and year: 5/2026 is May 2026 in a monthly series, 2/2026 the "
         "second quarter of 2026 in a quarterly one. An annual series shows the "
         "year alone.</dd>",
         "<dt>Level</dt>",
         "<dd>The value of the series in its own unit (an index, a rate, a "
         "price), observed up to the origin and forecast after it.</dd>",
         "<dt>Variation</dt>",
         "<dd>The change of the level over one period (a month or a quarter) and "
         "over one year. In per cent for the series modelled in logarithms, "
         "which are most; in the unit of the series for the others.</dd>",
         "<dt>SD (standard deviation)</dt>",
         "<dd>The risk of a forecast, in the scale of the figure it stands "
         "next to. Roughly two times out of three the outcome falls within one "
         "SD of the forecast, and nineteen out of twenty within two. That of "
         "the level grows with the distance to the origin.</dd>",
         "<dt>ERR</dt>",
         "<dd>Observed minus forecast, for the forecast made one period before: "
         "the surprise in each new figure. Positive when the figure came out "
         "above what was expected. In the scale of the variation.</dd>",
         "<dt>ERR/SD</dt>",
         "<dd>The surprise measured against its risk. It is what says whether a "
         "figure is abnormal: an ERR that is large for one series is ordinary "
         "for another.</dd>",
         "<dt>Signal</dt>",
         f"<dd>A last figure beyond {band:g} SD. A model that describes its "
         f"series well shows one about {p:.0f} times in a hundred, so a signal "
         "says that something special may have happened. It asks for an "
         "explanation; it does not say the model is wrong.</dd>",
         f"<dt>Too many data beyond {band:g} SD</dt>",
         "<dd>Several signals close together are an episode the model does not "
         "know, or a change that has stayed. While it lasts, the standard "
         "deviations and P+ of that series say less than they claim.</dd>",
         "<dt>Shading</dt>",
         "<dd>Shaded figures are forecasts; the others are observed.</dd>",
         "<dt>P+</dt>",
         "<dd>The probability, in per cent, that the variation over one year at "
         "the end of this year comes out above that of the end of last year: "
         "whether the series is expected to speed up. Near 50 the forecast "
         f"takes no side. It is never written above {P_MAX} or below {P_MIN}: "
         "no forecast is a certainty.</dd>",
         "<dt>Comments</dt>",
         "<dd>What the analyst declares about the forecast of a series: the "
         "special events its model accounts for, and the assumptions made.</dd>",
         "<dt>Advance figure</dt>",
         "<dd>A figure published before the final one (a flash estimate), "
         "which will replace it some weeks later. It is shown with a letter "
         "next to its date (" + ", ".join(f"{f}: {s}" for f, s in FLAGS.items())
         + ") and measured against its forecast like any other, to say at "
         "once whether it is abnormal.</dd>",
         "<dt>Provisional edition</dt>",
         "<dd>The bulletin issued when an advance figure arrives, with the "
         "forecasts made from it. The definitive edition of the same period "
         "follows with the final figure, and is the one the service is judged "
         "by; the provisional one stays as it was issued.</dd>",
         "<dt>Partial bulletin</dt>",
         "<dd>The figures of one period are published on different days. Until "
         "the last arrives the bulletin of that period is partial, and lists "
         "the series still to come.</dd>", "</dl>"]
    if index:
        B += ["<footer>", f'<p><a href="{_e(index, quote=True)}">Back to the '
              "bulletin</a></p>", "</footer>"]
    return _doc("How to read the bulletin", B)


def write(svc, folder: str, band: float = BAND, name: str = "") -> tuple[str, str]:
    """Write the bulletin and the page of keys in `folder`; their two paths.

    name: of the bulletin's page; "index.html", or the period ("2026-05.html")
    when the service was put together from the archive. The page of keys
    is the same for every bulletin of the folder, so it links back to none.
    """
    from .archive import _stem
    name = name or (_stem(svc.period) + ".html" if svc.period else "index.html")
    os.makedirs(folder, exist_ok=True)
    out = os.path.join(folder, name), os.path.join(folder, KEYS)
    for path, text in zip(out, (bulletin(svc, band, folder), keys(band))):
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
    from . import case as _case                 # the cases the bulletin links to
    here = os.path.dirname(os.path.abspath(svc.path)) if svc.path else os.getcwd()
    for c in svc.chapters:
        for e in c.entries:
            if e.case:
                _case.write_page(os.path.join(here, e.case),
                                 os.path.join(folder, _case.CASES))
    return out
