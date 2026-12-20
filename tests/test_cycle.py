"""The cycle: fuf's forecast from the last datum, the parameters held."""
import os
import shutil

import pytest

from janus_tseries import cycle, read_reports, read_service
from janus_tseries import mcp_server as M

D = os.path.join(os.path.dirname(__file__), "data")
MODEL = os.path.join(D, "cycle", "forecast_IPC_ES.inp")
E = 251                                     # the estimation window of the tests

try:
    FUF = cycle.find_fuf()
except ValueError:
    FUF = ""
needs_fuf = pytest.mark.skipif(not FUF, reason="fuf not found (set JANUS_FUF)")


def _draws_the_page(fuf):
    """fuf C draws the SPS page (NAME.pdf); the port, fuf-py, writes the .out
    and no page. Since BUG-0003 the tests may run with either."""
    import subprocess
    if not fuf:
        return False
    r = subprocess.run([fuf], capture_output=True, text=True, errors="replace",
                       timeout=30, stdin=subprocess.DEVNULL)
    return "Python port" not in r.stdout + r.stderr


DRAWS_PAGE = _draws_the_page(FUF)


def _service(tmp_path, n, extra="", csv=True):
    """A service of one series: the model cut to E data, and n data to date."""
    whole = cycle.read_model(MODEL)
    cut = cycle.Model(**{**whole.__dict__, "values": whole.values[:E]})
    os.makedirs(tmp_path / "models", exist_ok=True)
    (tmp_path / "models" / "forecast_IPC_ES.inp").write_text(cut.to(whole.values[:E]))
    rows = [f"{2002 + k // 12}-{k % 12 + 1:02d},{v!r}" if csv else repr(v)
            for k, v in enumerate(whole.values[:n])]
    (tmp_path / "ipc.csv").write_text("\n".join((["date,value"] if csv else []) + rows) + "\n")
    reg = tmp_path / "s.toml"
    reg.write_text("name = 'Prices'\narchive = 'kept'\n" + extra
                   + "[[chapter]]\ntitle = 'P'\n[[chapter.series]]\n"
                   "model = 'models/forecast_IPC_ES.inp'\ndata = 'ipc.csv'\n"
                   "title = 'CPI'\n")
    return str(reg)


def test_the_model_file_is_read_and_written_with_other_data():
    m = cycle.read_model(MODEL)
    assert (m.series, m.freq, m.period, m.year, len(m.values)) == (
        "IPC_ES", 12, 1, 2002, 263)
    assert (m.date(1), m.date(12), m.date(263)) == ("1/2002", "12/2002", "11/2023")
    text = m.to(m.values[:100]).split("\n")
    assert text[m._nobs] == " 100  1 2002 IPC_ES"
    assert text[:m._nobs] == m.lines[:m._nobs]                 # the model, untouched
    assert text[m._nobs + 1:m._data + 1] == m.lines[m._nobs + 1:m._data + 1]
    assert [float(x) for x in text[m._data + 1:] if x.strip()] == m.values[:100]
    with pytest.raises(ValueError, match="not an input file of fuf"):
        cycle.read_model(os.path.join(D, "fuf", "IPC_ES_m02.out"))


def test_the_plan_of_a_series(tmp_path):
    reg = _service(tmp_path, 263)
    (p,), site = __import__("janus_tseries.service", fromlist=["x"]).registry_plans(reg)
    assert (p.origin, len(p.values), p.revised) == ("11/2023", 263, 0)
    assert p.out == str(tmp_path / "work" / "2023-11" / "forecast_IPC_ES.out")
    assert site == str(tmp_path / "site")
    with pytest.raises(ValueError, match="run the cycle"):
        read_service(reg)
    # data that begin elsewhere, or too few
    lines = (tmp_path / "ipc.csv").read_text().splitlines()
    (tmp_path / "ipc.csv").write_text("\n".join([lines[0]] + lines[2:]) + "\n")
    with pytest.raises(ValueError, match="begins at 2/2002 and has no 1/2002"):
        cycle.plan(str(tmp_path / "models" / "forecast_IPC_ES.inp"),
                   str(tmp_path / "ipc.csv"), "w")
    # a longer history is taken from the first datum of the model on
    (tmp_path / "ipc.csv").write_text("\n".join(
        [lines[0], "2001-11,1.0", "2001-12,2.0"] + lines[1:]) + "\n")
    p = cycle.plan(str(tmp_path / "models" / "forecast_IPC_ES.inp"),
                   str(tmp_path / "ipc.csv"), "w")
    assert (p.origin, len(p.values), p.revised) == ("11/2023", 263, 0)
    (tmp_path / "ipc.csv").write_text("\n".join(lines[:50]) + "\n")
    with pytest.raises(ValueError, match="fewer than the 251"):
        cycle.plan(str(tmp_path / "models" / "forecast_IPC_ES.inp"),
                   str(tmp_path / "ipc.csv"), "w")


def test_a_revision_of_the_window_is_said(tmp_path):
    _service(tmp_path, 263, csv=False)
    v = (tmp_path / "ipc.csv").read_text().splitlines()
    v[10] = repr(float(v[10]) + 0.5)
    (tmp_path / "ipc.csv").write_text("\n".join(v) + "\n")
    p = cycle.plan(str(tmp_path / "models" / "forecast_IPC_ES.inp"),
                   str(tmp_path / "ipc.csv"), "w")
    assert p.revised == 1 and p.change == pytest.approx(0.5)


@needs_fuf
def test_the_cycle_forecasts_like_fuf_on_the_whole_file(tmp_path):
    """The parameters held and the data extended to the origin: the table is
    the one fuf writes from the file that had them all."""
    c = cycle.run(_service(tmp_path, 263))
    mine, = read_reports(c.plans[0].out)
    ref, = read_reports(os.path.join(D, "fuf", "IPC_ES_m02.out"))
    assert mine.origin == ref.origin and len(mine.lines) == len(ref.lines)
    for a, b in zip(mine.lines, ref.lines):
        for f in ("level", "level_sd", "period", "period_sd", "annual", "annual_sd",
                  "err"):
            x, y = getattr(a, f), getattr(b, f)
            assert (x is None) == (y is None) and (x is None or abs(x - y) < 2e-4), \
                (a.date, f)


@needs_fuf
def test_month_after_month(tmp_path):
    reg = _service(tmp_path, 261)
    c = cycle.run(reg)
    assert c.archived.series == [("IPC_ES", "9/2023", True)]
    assert c.archived.bulletins == [("9/2023", "kept")]
    assert [os.path.basename(p) for p in c.pages] == ["index.html", "2023-09.html",
                                                      "keys.html"]
    assert "origin 9/2023, 10 data after the 251" in c.report()
    # the same again: nothing new
    again = cycle.run(reg)
    assert again.archived.series == [("IPC_ES", "9/2023", False)]
    # the next figure arrives
    c = cycle.run(_service(tmp_path, 262))
    assert c.archived.series == [("IPC_ES", "10/2023", True)]
    assert sorted(os.listdir(tmp_path / "kept" / "IPC_ES")) == ["2023-09.out",
                                                               "2023-10.out"]
    assert sorted(os.listdir(tmp_path / "work")) == ["2023-09", "2023-10"]
    # each bulletin links to the page fuf drew from ITS origin (fuf C draws
    # it; fuf-py does not)
    if DRAWS_PAGE:
        for name, folder in (("index.html", "2023-10"), ("2023-09.html", "2023-09")):
            h = (tmp_path / "site" / name).read_text()
            assert f'href="../work/{folder}/forecast_IPC_ES.pdf"' in h
        assert (tmp_path / "work" / "2023-10" / "forecast_IPC_ES.pdf").exists()
    # a datum revised with no new one: the forecast of that origin is on record
    v = (tmp_path / "ipc.csv").read_text().splitlines()
    v[-1] = v[-1].split(",")[0] + "," + repr(float(v[-1].split(",")[1]) + 1.0)
    (tmp_path / "ipc.csv").write_text("\n".join(v) + "\n")
    c = cycle.run(reg)
    assert "already on record and different" in c.refused
    assert "NOT ARCHIVED" in c.report()
    # the record reads back the one-step forecast of 9/2023 against 10/2023
    assert "RECORD OF THE SERVICE: IPC_ES" in M.service_record(registry=reg)


@needs_fuf
def test_the_tool_and_the_command(tmp_path, capsys):
    reg = _service(tmp_path, 263)
    out = M.run_cycle(reg)
    assert out.startswith("1 series forecast by fuf, parameters held:")
    assert "Bulletin of 11/2023: kept" in out
    assert cycle.main([reg]) == 0
    assert "already there" in capsys.readouterr().out
    assert M.run_cycle("nowhere.toml").startswith("NOT RUN")
    assert M.run_cycle(reg, fuf="no-such-fuf").startswith("NOT RUN: fuf not found")
    assert M.run_cycle(reg, fuf="true").startswith("NOT RUN:") and \
        "not the program fuf" in M.run_cycle(reg, fuf="true")
    assert cycle.main([str(tmp_path / "none.toml")]) == 1


def test_the_last_data_that_are_not_final_are_left_out(tmp_path):
    """Eurostat's flash estimate (flag e) is replaced weeks later: the origin
    is the last final figure, unless the registry says otherwise."""
    _service(tmp_path, 263)
    model = str(tmp_path / "models" / "forecast_IPC_ES.inp")
    rows = (tmp_path / "ipc.csv").read_text().splitlines()
    flagged = (["date,value,flag"] + [r + "," for r in rows[1:-2]]
               + [rows[-2] + ",p", rows[-1] + ",e"])
    (tmp_path / "ipc.csv").write_text("\n".join(flagged) + "\n")
    p = cycle.plan(model, str(tmp_path / "ipc.csv"), "w")
    assert (p.origin, len(p.values)) == ("9/2023", 261)
    assert p.left_out == [("10/2023", "p"), ("11/2023", "e")]
    c = cycle.Cycle([p])
    assert "    11/2023 left out: not the final figure (flag e)" in c.report()
    q = cycle.plan(model, str(tmp_path / "ipc.csv"), "w", provisional="use")
    assert (q.origin, q.left_out) == ("11/2023", [])
    # a flag in the middle is a datum like any other
    flagged[100] = flagged[100].rstrip(",") + ",e"
    (tmp_path / "ipc.csv").write_text("\n".join(flagged) + "\n")
    assert len(cycle.plan(model, str(tmp_path / "ipc.csv"), "w").values) == 261
    with pytest.raises(ValueError, match="skip"):
        cycle.plan(model, str(tmp_path / "ipc.csv"), "w", provisional="maybe")
    # the registry says which
    from janus_tseries.service import registry_plans
    reg = tmp_path / "s.toml"
    reg.write_text("provisional = 'use'\n" + reg.read_text())
    (p,), _ = registry_plans(str(reg))
    assert p.origin == "11/2023"


@needs_fuf
def test_the_evaluation_of_a_univariate_model_by_fuf(tmp_path):
    from janus_tseries import compare, read_evaluation
    _service(tmp_path, 263)
    model = str(tmp_path / "models" / "forecast_IPC_ES.inp")
    out = str(tmp_path / "ev.csv")
    assert cycle.evaluate(model, str(tmp_path / "ipc.csv"), out) == (
        "IPC_ES", E, 12, sum(range(1, 13)))
    ev = read_evaluation(out)
    assert (ev.source, ev.series) == ("fuf", ["IPC_ES"])
    assert sorted({r.origin for r in ev.rows}) == list(range(E, 263))
    # the last origin with an outcome: its forecast is that of the cycle's report
    c = cycle.run(_service(tmp_path, 262))
    rep, = read_reports(c.plans[0].out)
    last, = [r for r in ev.rows if r.origin == 262]
    assert last.horizon == 1 and last.forecast == rep.forecasts[0].level
    assert last.actual == cycle.read_model(MODEL).values[262]
    # an evaluation like the others: compared with itself, no difference
    k = compare(ev, ev, "IPC_ES")
    assert all(h.ratio == 1.0 for h in k.horizons)
    t = M.evaluate_univariate(model, str(tmp_path / "ipc.csv"), out)
    assert t.startswith("IPC_ES: 11 origins after the 251 data") and "66 forecasts" in t  # 262 data now
    assert M.evaluate_univariate(model, "nowhere.csv", out).startswith("NOT RUN")


@needs_fuf
def test_an_advance_figure_gives_a_provisional_edition_next_to_the_definitive(tmp_path):
    """The flash estimate of a month: the service speaks (a provisional
    edition, forecasts from the flash, the flag by its date) and the
    definitive edition of the origin before stays as it was, with the
    advance figure tracked; the final figure brings the definitive one."""
    import math
    reg = _service(tmp_path, 263)
    rows = (tmp_path / "ipc.csv").read_text().splitlines()
    final = "\n".join(["date,value,flag"] + [r + "," for r in rows[1:]]) + "\n"
    (tmp_path / "ipc.csv").write_text(
        "\n".join(["date,value,flag"] + [r + "," for r in rows[1:-1]]
                  + [rows[-1] + ",e"]) + "\n")
    c = cycle.run(reg)
    p, = c.plans
    assert (p.origin, p.left_out, p.track) == ("10/2023", [("11/2023", "e")], True)
    assert os.path.exists(p.advance_out)
    svc = read_service(reg)
    e, = svc.chapters[0].entries
    a, = e.advance
    assert e.report.origin.strip() == "10/2023"     # the forecasts: from the final
    assert (a.date, a.flag, a.status) == ("11/2023", "e", "estimated")
    # fuf's own error of the advance figure is the forecast of the service
    # against it (the table has four decimals)
    f = e.report.forecasts[0].level
    assert a.err == pytest.approx(100 * math.log(p.advance[0] / f), abs=2e-4)
    assert a.z == a.err / svc.chapters[0].tracking().tracks[0].sd
    assert c.advances == [("P", "CPI", "11/2023", "e", a.z)]
    out = c.report()
    assert "11/2023 left out: not the final figure (flag e); tracked as an " \
           "advance figure" in out
    assert "Advance figure of IPC_ES, 11/2023 e: kept" in out
    text = svc.bulletin()
    assert "ADVANCE FIGURES: 1 not final" in text and "11/2023e" in text
    assert "advance figure (estimated), not final" in text
    # the pages: the provisional edition is the bulletin of now, and it is
    # kept under its own name; the definitive one of the origin before, too
    assert [os.path.basename(q) for q in c.pages] == [
        "index.html", "2023-11.e.html", "2023-10.html", "keys.html"]
    prov = svc.provisional()
    assert (prov.edition, prov.definitive, prov.origins()) == ("e", "10/2023",
                                                               ["11/2023"])
    q, = prov.chapters[0].entries
    assert q.report is e.advance_report and q.flag == "e" and not q.advance
    if DRAWS_PAGE:                          # fuf C draws it; fuf-py does not
        assert q.page.endswith(os.path.join("2023-10", "advance", "forecast_IPC_ES.pdf"))
    ptext = prov.bulletin()
    assert "PROVISIONAL EDITION: the last figure of 1 series is not final" in ptext
    assert "11/2023e" in ptext and "ADVANCE FIGURES" not in ptext
    assert prov.provisional() is None
    index = open(c.pages[0]).read()
    assert open(c.pages[1]).read() == index
    assert "<h3>Provisional edition</h3>" in index and 'href="2023-10.html"' in index
    assert "<td>11/2023 e</td>" in index
    assert "Bulletin of 11/2023 e: provisional edition, kept" in out
    assert (tmp_path / "kept" / "bulletins" / "2023-11.e.txt").read_text() == \
        ptext + "\n"
    page = open(c.pages[2]).read()
    assert "<td>11/2023 e</td>" in page and "Advance figures: 1 not final" in page
    assert "Provisional edition</h3>" not in page
    assert "Advance figure" in open(os.path.join(os.path.dirname(c.pages[0]),
                                                 "keys.html")).read()
    kept = tmp_path / "kept" / "IPC_ES" / "advance" / "2023-11.e.out"
    assert kept.read_text() == e.advance_report.text
    # the record is made of final figures: it does not read the advance run
    assert [r.origin.strip() for r in
            __import__("janus_tseries").read_archive(str(tmp_path / "kept"))
            .reports["IPC_ES"]] == ["10/2023"]
    assert "Advance figure of IPC_ES, 11/2023 e: already on record" in \
        cycle.run(reg).report()
    # the final figure arrives: a new origin, no advance, what was kept stays
    first = kept.read_text()
    (tmp_path / "ipc.csv").write_text(final)
    c = cycle.run(reg)
    assert (c.plans[0].origin, c.plans[0].track, c.advances) == ("11/2023", False, [])
    assert "ADVANCE" not in read_service(reg).bulletin()
    assert kept.read_text() == first
    assert [os.path.basename(q) for q in c.pages] == [
        "index.html", "2023-11.html", "keys.html"]
    assert "Provisional edition" not in open(c.pages[0]).read()
    assert "Bulletin of 11/2023: kept" in c.report()
    assert sorted(os.listdir(tmp_path / "kept" / "bulletins")) == [
        "2023-10.txt", "2023-11.e.txt", "2023-11.txt"]
    # the bulletin of the period before, from the archive, shows none either
    assert "ADVANCE" not in read_service(reg).at("10/2023").bulletin()
    # "skip" leaves it out and tracks nothing
    (tmp_path / "ipc.csv").write_text(final.rstrip()[:-1] + ",e\n")
    (tmp_path / "s.toml").write_text("provisional = 'skip'\n"
                                     + (tmp_path / "s.toml").read_text())
    c = cycle.run(reg)
    assert (c.plans[0].origin, c.plans[0].track, c.advances) == ("10/2023", False, [])


def test_two_series_of_one_name_are_refused_before_anything_is_written(tmp_path):
    """A shadow model whose file kept the name of the series of the service:
    the cycle died with the raw error of the system, half archived."""
    from janus_tseries.archive import archive_reports
    import dataclasses
    r, = [x for x in read_reports(os.path.join(D, "fuf", "IPC_ES_m02.out"))][:1]
    other = dataclasses.replace(r, text=r.text + " ")
    with pytest.raises(ValueError, match="two series of the service have the same name"):
        archive_reports(str(tmp_path / "a"), [r, other])
    assert not os.path.exists(tmp_path / "a")           # nothing half done
    assert archive_reports(str(tmp_path / "a"), [r, r]) == [
        (r.series, r.origin.strip(), True)] * 2          # the same twice is one
    reg = tmp_path / "s.toml"
    shutil.copy(os.path.join(D, "fuf", "IPC_ES_m02.out"), tmp_path / "a.out")
    (tmp_path / "b.out").write_text(
        open(os.path.join(D, "fuf", "IPC_ES_m02.out")).read().replace(
            "LEAD TIME FOR FORECASTING", "LEAD  TIME FOR FORECASTING".replace("  ", " "), 1)
        .replace("FORECAST REPORT", "FORECAST REPORT ", 1))
    reg.write_text("name = 'S'\n[[chapter]]\ntitle = 'P'\n"
                   "[[chapter.series]]\nout = 'a.out'\ntitle = 'model'\n"
                   "[[chapter.series]]\nout = 'b.out'\ntitle = 'shadow'\n")
    with pytest.raises(ValueError, match="two series are called IPC_ES .'model' and 'shadow'"):
        read_service(str(reg))


def test_a_model_file_that_is_not_there_says_what_writes_it(tmp_path):
    with pytest.raises(ValueError, match="fue NAME -f H"):
        cycle.read_model(str(tmp_path / "forecast_X.inp"))
    assert "`fue NAME -f H`" in M.evaluate_univariate(
        str(tmp_path / "forecast_X.inp"), str(tmp_path / "x.csv"), str(tmp_path / "o.csv"))
