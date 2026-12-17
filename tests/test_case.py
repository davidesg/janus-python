"""The case of a series: the dossier of its guion, the sheets, the check."""
import json
import os
import shutil

import pytest

from janus_tseries import case
from janus_tseries import mcp_server as M

D = os.path.join(os.path.dirname(__file__), "data", "case")
try:
    FUE = case.find_fue()
except ValueError:
    FUE = ""
needs_fue = pytest.mark.skipif(not FUE, reason="fue not found (set JANUS_FUE)")


def _guion(tmp_path):
    g = {"series": "D", "entries": [
        {"version": 1, "name": "lambda", "inp_path": "", "decision": "lambda = 0",
         "rationale": "price index", "kind": "decision", "status": "adopted"},
        {"version": 2, "name": "m01", "inp_path": "/x/D_m01.inp",
         "decision": "AR(1)", "rationale": "lag 1 of the pacf",
         "problems_found": "Q rejects\n at 12",
         "stats": {"loglik": 8.69, "aic": -1.0, "bic": 2.0, "sigma_a": 0.2,
                   "q_pass": False, "nobs": 216},
         "contrastes": [
             {"contraste": "DCD", "corrida": 1, "estadistico": 9.9},
             {"contraste": "Shin-Fuller", "corrida": 2, "hipotesis": "rho = 1 - 4/n",
              "estadistico": 4.16, "nombre_estadistico": "Phi_1u", "critico": 1.75,
              "veredicto": "se rechaza:\n AR estacionario"},
             {"contraste": "MEG", "corrida": 2, "frecuencia": 4,
              "estadistico": None, "p_valor": 0.2}],
         "factorizacion": [{"corrida": 1, "tipo": "complejo", "modulo": 0.84,
                            "periodo": 3.06, "se_periodo": 0.05}]}]}
    p = tmp_path / "guion.json"
    p.write_text(json.dumps(g))
    return str(p)


def test_the_protocol_is_in_the_package():
    t = case.protocol()
    assert t.startswith("# Writing up a case") and "TWO LAYERS OF ONE WHOLE" in t
    assert t.startswith("# Writing up a case: protocol (version %s," % case.VERSION)
    assert "DRAFT" not in t and "[B1]" not in t and "[decision" not in t
    assert "provisional-model" in case.difficulties()
    assert M.case_protocol() == t


def test_the_dossier_of_a_guion(tmp_path):
    series, steps = case.read_guion(_guion(tmp_path))
    assert series == "D" and [(s.n, s.kind, s.file) for s in steps] == [
        (1, "decision", ""), (2, "model", "D_m01")]
    t = M.case_dossier(_guion(tmp_path))
    assert t.startswith("DOSSIER OF D: 2 entries of the guion, 1 of them models.")
    assert "[2] m01  (file D_m01)" in t and "    found: Q rejects at 12" in t
    assert "loglik 8.6900" in t and "q_pass False" in t
    assert "aic" not in t and "bic" not in t      # they stay in the guion
    # the tests art recorded, of the last run only, and the roots of the AR
    assert ("    test: Shin-Fuller; H0: rho = 1 - 4/n; Phi_1u = 4.16; critical "
            "value (5%) 1.75; se rechaza: AR estacionario") in t
    assert "    test: MEG (frecuencia 4); no statistic; p = 0.2" in t
    assert "DCD" not in t
    assert "    root: tipo complejo, modulo 0.84, periodo 3.06, se_periodo 0.05" in t
    assert "from [1]" not in t
    (tmp_path / "no.json").write_text("[1, 2]")
    assert M.case_dossier(str(tmp_path / "no.json")).startswith("NOT READ")
    assert M.case_dossier("nowhere.json").startswith("NOT READ")


@needs_fue
def test_the_sheet_of_a_model_is_the_page_fue_draws(tmp_path):
    for f in ("D.pre", "D.out"):
        shutil.copy(os.path.join(D, f), tmp_path / f)
    s = case.sheet("DX.3", str(tmp_path / "D.pre"), str(tmp_path / "sheets"), engine="c")
    assert os.path.basename(s.page) == "DX3.pdf" and os.path.getsize(s.page) > 1000
    assert s.record is not None and s.logelf == pytest.approx(s.record, abs=1e-4)
    out = M.model_sheets({"DX.3": str(tmp_path / "D.pre")}, str(tmp_path / "sheets"), engine="c")
    assert out.startswith("DX.3: ") and "as on record" in out
    # there is no .inp next to it: run from the optimum, and it says so
    assert s.from_optimum and "FROM THE OPTIMUM (.pre)" in out
    assert s.gap < 1e-4 and 0 <= s.se_gap < 0.02
    # with the .inp, that is the one estimated again: as the first time
    shutil.copy(os.path.join(D, "D.inp"), tmp_path / "D.inp")
    s = case.sheet("DX.3", str(tmp_path / "D.pre"), str(tmp_path / "sheets"), engine="c")
    assert s.source == str(tmp_path / "D.inp") and not s.from_optimum
    assert (s.gap, s.se_gap) == (0.0, 0.0)          # the record, to the last digit
    out = M.model_sheets({"DX.3": str(tmp_path / "D.inp")}, str(tmp_path / "sheets"), engine="c")
    assert "standard errors within 0% of the record" in out and "OPTIMUM" not in out
    os.remove(tmp_path / "D.inp")
    # a .pre that is not the optimum on record gives no sheet
    rec = (tmp_path / "D.out").read_text()
    (tmp_path / "D.out").write_text(rec.replace("logelf:   8.69", "logelf:   9.69"))
    with pytest.raises(ValueError, match="not the optimum on record"):
        case.sheet("DX.3", str(tmp_path / "D.pre"), str(tmp_path / "sheets"), engine="c")
    assert "NO SHEET" in M.model_sheets({"DX.3": str(tmp_path / "D.pre")},
                                        str(tmp_path / "sheets"), engine="c")
    # with no record next to it, it says so
    os.remove(tmp_path / "D.out")
    assert "NOT CHECKED" in M.model_sheets({"DX.3": str(tmp_path / "D.pre")},
                                           str(tmp_path / "sheets"), engine="c")
    with pytest.raises(ValueError, match="MNEMONIC.NUMBER"):
        case.sheet("model3", str(tmp_path / "D.pre"), str(tmp_path / "sheets"), engine="c")


HEAD = "".join("    %-14s%s\n" % (h, {"Difficulties": "calendar-effect",
                                       "Protocol": case.VERSION}.get(h, "x"))
               for h in case.HEADER) + "\n"


def test_the_check_of_a_draft(tmp_path):
    # the notation of an impulse is no first person, nor is I(1)
    assert case.check("# D\n\n" + HEAD + "In DX.1 the series is I(1) and \u03be^I enters.\n\n"
                      "## Key to the guion\n\n| DX.1 | fue m00 |\n") == []
    good = ("# D\n\n" + HEAD + "The residual acf of DX.1 has a value of 0.3 at lag 1, so an "
            "AR(1) is specified and Model DX.2 is obtained. DX.2 seems adequate.\n\n"
            "## Key to the record\n\n    DX.1 m00   DX.2 m01\n")
    assert case.check(good) == []
    bad = ("We tried an AR(1) in DX.2 and it converged; the AIC is lower, so "
           "it is the best model. [MISSING: the source]\n")
    found = case.check(bad)
    for what in ("first person", "a verb of process", "the computation",
                 "an information criterion", "a certainty", "still missing",
                 "no key"):
        assert any(f.startswith(what) for f in found), what
    typed = good + "\n    (1 − 0.31 B)(1 − 0.23 B^12) N_t = a_t\n        (0.06)    (0.07)\n"
    assert case.check(typed) == ["an equation typed by hand: show the sheet of "
                                 "the model instead (its image)"]
    # the form: plain paragraphs
    formed = good.replace("The residual acf", "**ARMA: Model DX.2.** The residual acf")
    assert any(f.startswith("a paragraph opens with a title in bold")
               for f in case.check(formed))
    assert "a list in the prose: paragraphs" in case.check(
        good.replace("The residual acf", "- one\n- two\n\nThe residual acf"))
    assert case.check(good.replace("DX.2 seems adequate.",
                                   "DX.2 seems adequate in\n2021. The rest.")) == []
    assert any("a table before the key" in f for f in case.check(
        good.replace("## Key", "| a | b |\n|---|---|\n\n## Key")))
    assert any("words of prose" in f for f in case.check(
        good.replace("DX.2 seems adequate.", "word " * (case.LONG + 1))))
    # a hole is a hole however it is written; a fact needs its bracket
    assert case.check(good.replace("DX.2 seems adequate.",
                                   "DX.2 seems adequate [source MISSING].")) == [
        "still missing: [source MISSING]"]
    fact = good.replace("DX.2 seems adequate.", "It coincides with the X Act.")
    assert any(f.startswith("an external fact with neither") for f in case.check(fact))
    assert case.check(fact.replace("Act.", "Act [source: fue report, 2021].")) == []
    assert case.check(fact.replace("Act.", "Act [MISSING: source].")) == [
        "still missing: [MISSING: source]"]
    many = good.replace("DX.2 seems adequate.", " ".join(
        f"The value is {k}.5 in 3/2022." for k in range(case.NUMBERS + 1)))
    assert any("numbers in one paragraph" in f for f in case.check(many))
    assert case.check(good.replace(HEAD, "    Series   x\n\n")) == [
        "the header lacks: Source, Frequency, Purpose, Sample, Final model, "
        "Difficulties, Units, Protocol, Record"]
    # the words that hide what was done
    infl = good.replace("DX.2 seems adequate.", "The step is kept because it is influential.")
    assert any(f.startswith('"influential" without') for f in case.check(infl))
    assert case.check(good.replace(
        "DX.2 seems adequate.", "It is influential: the AR coefficient moves by 1.8 "
        "standard errors without it.")) == []
    assert any("a word of the workshop" in f for f in case.check(
        good.replace("DX.2 seems adequate.", "The witness goes to the boundary.")))
    fc = good.replace("## Key", "## Forecasting\n\nThe ratio is 1.04.\n\n## Key")
    assert "the section on forecasting does not say what to watch" in case.check(fc)
    assert case.check(fc.replace("The ratio is 1.04.", "The ratio is 1.04. What to "
                                 "watch: errors of one sign.")) == []
    assert "no model is named (MNEMONIC.NUMBER)" in case.check("Nothing here.\n")
    # the sheets: one per model named, none more
    os.makedirs(tmp_path / "s")
    (tmp_path / "s" / "DX1.pdf").write_text("x")
    (tmp_path / "s" / "DX9.pdf").write_text("x")
    found = case.check(good, str(tmp_path / "s"))
    assert found == ["DX.2 is named and has no sheet",
                     "the sheet DX9.pdf is of no model named in the draft"]
    (tmp_path / "c.md").write_text(good)
    assert M.case_check(str(tmp_path / "c.md")).startswith("Nothing found")
    assert M.case_check(str(tmp_path / "c.md"), str(tmp_path / "s")).startswith("3 to see")   # and the guion of the header
    assert M.case_check("nowhere.md").startswith("NOT READ")


def test_the_page_of_a_case_and_its_place_in_a_service(tmp_path):
    """case/D.md with its sheets -> cases/D.html with them in cases/D/, and
    the bulletin of the service links to it."""
    from janus_tseries import read_service
    here = os.path.dirname(__file__)
    shutil.copytree(os.path.join(here, "data", "fuf"), tmp_path / "fuf")
    out = sorted(f for f in os.listdir(tmp_path / "fuf") if f.endswith(".out"))[0]
    cdir = tmp_path / "models" / "D" / "case"
    os.makedirs(cdir / "sheets")
    for n in ("DX1", "DX2", "DX10"):
        (cdir / "sheets" / (n + ".png")).write_bytes(b"png")
        (cdir / "sheets" / (n + ".pdf")).write_bytes(b"pdf")
    (cdir / "D.md").write_text(
        "# A price index (DX)\n\n    Series        D: an index\n"
        "                  of prices\n    Purpose       forecasting\n\n"
        "The index is modelled in logarithms.\n\n## Analysis\n\n"
        "Model DX.2 is obtained. [MISSING: the source.]\n\n"
        "## Final model: DX.2\n\n![Sheet of DX.2](sheets/DX2.png)\n\n"
        "## Key to the record\n\n    DX.1 m00   DX.2 m01\n\n"
        "## Sheets\n\n<details>by hand</details>\n")
    page = case.write_page(str(cdir / "D.md"), str(tmp_path / "site" / "cases"))
    assert page == str(tmp_path / "site" / "cases" / "D.html")
    assert sorted(os.listdir(tmp_path / "site" / "cases" / "D")) == sorted(
        n + e for n in ("DX1", "DX2", "DX10") for e in (".pdf", ".png"))
    h = open(page).read()
    assert "<title>A price index (DX)</title>" in h
    assert "<dt>Series</dt><dd>D: an index of prices</dd>" in h
    assert '<span class="miss">[MISSING: the source.]</span>' in h
    assert '<a href="D/DX2.pdf"><img src="D/DX2.png" alt="Sheet of DX.2"></a>' in h
    assert "<pre>DX.1 m00   DX.2 m01</pre>" in h and "by hand" not in h
    # the sheets after the key, in the order of the models
    assert [m for m in __import__("re").findall(r"<summary>(.*?)</summary>", h)] == [
        "DX.1", "DX.2", "DX.10"]
    assert M.case_page(str(cdir / "D.md"), str(tmp_path / "p")).startswith("Page: ")
    assert M.case_page("nowhere.md", str(tmp_path / "p")).startswith("NOT WRITTEN")
    # in a service
    reg = tmp_path / "s.toml"
    reg.write_text("name = 'S'\n[[chapter]]\ntitle = 'P'\n[[chapter.series]]\n"
                   f"out = 'fuf/{out}'\ncase = 'models/D/case/D.md'\n")
    svc = read_service(str(reg))
    index, _ = svc.write_html(str(tmp_path / "web"))
    assert '<a href="cases/D.html">its analysis</a>' in open(index).read()
    assert os.path.exists(tmp_path / "web" / "cases" / "D.html")
    reg.write_text(reg.read_text().replace("case/D.md", "case/no.md"))
    with pytest.raises(ValueError, match="does not exist"):
        read_service(str(reg))


def _python_sheets():
    try:
        return case.page_engine("python") == "python"
    except ValueError:
        return False


@pytest.mark.skipif(not _python_sheets(), reason="needs fue.page and pyfug's eqpage")
def test_the_sheet_drawn_in_python_is_the_same_estimation(tmp_path):
    """fue-python and pyfug draw the page: no program, the same likelihood
    as the record, and the coefficients of the sheet as data."""
    for f in ("D.inp", "D.pre", "D.out"):
        shutil.copy(os.path.join(D, f), tmp_path / f)
    s = case.sheet("DX.3", str(tmp_path / "D.pre"), str(tmp_path / "sheets"),
                   engine="python")
    assert s.engine == "python" and s.source == str(tmp_path / "D.inp")
    assert os.path.getsize(s.page) > 1000 and os.path.getsize(s.image) > 1000
    assert s.logelf == pytest.approx(s.record, abs=1e-4)
    assert s.gap < 1e-3 and s.se_gap < 0.02
    d = json.loads(open(s.data).read())
    assert d["residuals"] == "ADX3" and "parts" in d
    left = sorted(os.listdir(tmp_path / "sheets"))
    assert left == ["DX3.json", "DX3.out", "DX3.pdf", "DX3.png"]
    out = M.model_sheets({"DX.3": str(tmp_path / "D.inp")}, str(tmp_path / "sheets"),
                         engine="python")
    assert "as on record" in out and "DX3.json" in out


def test_the_engine_of_the_sheets(monkeypatch):
    monkeypatch.delenv("JANUS_SHEETS", raising=False)
    assert case.page_engine("c") == "c"
    if FUE:                                         # the program, when there is one
        assert case.page_engine() == "c"
    assert case.page_engine("", fue="/some/fue") == "c"    # a program was given
    monkeypatch.setenv("JANUS_SHEETS", "c")
    assert case.page_engine() == "c"
    with pytest.raises(ValueError, match="python or c"):
        case.page_engine("latex")


# ------------------------------------------- the draft against its record

def _case(tmp_path, body, status="adopted", final="DX.1"):
    """A case of one model whose sheet is the text output of tests/data."""
    (tmp_path / "case" / "sheets").mkdir(parents=True)
    for ext in ("out", "pdf"):
        shutil.copy(os.path.join(D, "D.out"), tmp_path / "case" / "sheets" / f"DX1.{ext}")
    (tmp_path / "guion.json").write_text(json.dumps({"series": "D", "entries": [
        {"version": 1, "name": "m00", "inp_path": "/x/D.inp", "status": "dead-end",
         "timestamp": "2026-01-01T10:00:00", "stats": {"loglik": 3.69, "nobs": 215}},
        {"version": 2, "name": "m01", "inp_path": "/x/D.inp", "status": status,
         "timestamp": "2026-01-02T10:00:00",
         "stats": {"loglik": 8.69, "nobs": 215},
         "contrastes": [{"contraste": "DCD", "corrida": 1, "estadistico": 4.16}]}]}))
    head = HEAD.replace("Final model   x", f"Final model   {final} (entry 2)") \
               .replace("Record        x", "Record        guion.json") \
               .replace("Frequency     x", "Frequency     monthly")
    text = ("# D\n\n" + head + body + "\n\n## Key to the record\n\n"
            "    DX.1    entry 2    D\n")
    p = tmp_path / "case" / "D.md"
    p.write_text(text)
    return str(p), str(tmp_path / "case" / "sheets")


FULL = ("The residuals of DX.1 exceed three standard deviations in 11/2007 (+3.15) "
        "and 4/2019 (+3.30), and its acf is outside the bands at lags 5, 11, 12 "
        "and 36. Q at lag 39, 36 d.f., is 44.80.")


def test_the_sheet_of_a_model_as_a_reader_sees_it():
    from janus_tseries import sheetread
    f = sheetread.read_out(os.path.join(D, "D.out"))
    assert (f.nobs, len(f.residuals), len(f.acf), len(f.pacf)) == (215, 215, 39, 39)
    assert [(d, round(z, 2)) for _, d, z in f.beyond(3.0)] == [
        ("11/2007", 3.15), ("4/2019", 3.30)]
    assert [k for k, _ in f.out_of_band("acf")] == [5, 11, 12, 36]
    assert f.q[-1] == (39, 44.80, 36) and len(f.weak()) == 7
    t = "\n".join(sheetread.sheet_list(f))
    assert "7 below twice their standard error" in t
    assert "residuals beyond three standard deviations: 2: 11/2007 (+3.15)" in t
    assert "Q: at lag 12, 9 d.f., 23.31" in t
    with pytest.raises(ValueError):
        sheetread.read_out(os.path.join(D, "D.inp"))


def test_a_case_that_says_what_its_sheet_has(tmp_path):
    c, s = _case(tmp_path, FULL + " The first-order term enters (likelihood ratio "
                 "10.00, 1 d.f.) and the test gives 4.16 (likelihood ratio 4.16).")
    assert case.check(open(c).read(), s, c) == []


def test_what_the_final_model_leaves_unsaid(tmp_path):
    c, s = _case(tmp_path, "DX.1 shows no evidence of misspecification.")
    f = case.check(open(c).read(), s, c)
    assert any("residual of +3.15 in 11/2007" in x for x in f)
    assert any("residual of +3.30 in 4/2019" in x for x in f)
    assert any("lag 5 (-0.150), lag 11 (+0.220), lag 12 (+0.139), lag 36 (+0.171)" in x
               and "those lags" in x for x in f)
    assert sum("is given as adequate" in x for x in f) == 1


def test_sentences_the_sheet_contradicts(tmp_path):
    c, s = _case(tmp_path, FULL + " The acf of DX.1 is within the bands, and all the "
                 "harmonics are significant. Q(36) = 51.2, and the residual of 4/2019 "
                 "(+3.80) is the largest. Its AR term is 0.30 (0.07).")
    f = case.check(open(c).read(), s, c)
    assert any(x.startswith('"within the bands" of DX.1') for x in f)
    assert any(x.startswith('"all ... significant" of DX.1; its sheet has 7') for x in f)
    assert any(x.startswith("Q(36) = 51.2 of DX.1: its sheet has Q 23.31") for x in f)
    assert any("4/2019 (+3.80) of DX.1: its sheet has +3.30" in x for x in f)
    assert any(x.startswith("0.30 (0.07): no coefficient") for x in f)
    # a figure of another model named in the same paragraph is not an error
    c3, s3 = _case(tmp_path / "c", FULL + " DX.2 differs. It has Q(36) = 44.80, and "
                   "its residual of 4/2019 (+3.30) stays.")
    shutil.copy(os.path.join(D, "D.out"), os.path.join(s3, "DX2.out"))
    shutil.copy(os.path.join(D, "D.out"), os.path.join(s3, "DX2.pdf"))
    assert not any("its sheet has" in x for x in case.check(open(c3).read(), s3, c3))
    # what the sheet has is not found: per cent or not, with its sign or not
    c2, s2 = _case(tmp_path / "b", FULL + " The AR terms of DX.1 are 0.087 (0.067) "
                   "and 7.7 (6.8), neither significant.")
    assert case.check(open(c2).read(), s2, c2) == []


def test_the_record_of_a_case(tmp_path):
    c, s = _case(tmp_path, FULL + " The term enters (likelihood ratio 7.31).",
                 status="exploring")
    f = case.check(open(c).read(), s, c)
    assert any('entry 2 (m01) of the guion, whose status is "exploring"' in x for x in f)
    assert any(x.startswith("likelihood ratio 7.31: it is not the statistic") for x in f)
    # an entry later than the case: the dossier is old
    g = json.load(open(tmp_path / "guion.json"))
    g["entries"][1].update(status="adopted", timestamp="2999-01-01T00:00:00")
    (tmp_path / "guion.json").write_text(json.dumps(g))
    assert any("has 1 entry later than the case (2 m01)" in x
               for x in case.check(open(c).read(), s, c))
    t = open(c).read().replace("Record        guion.json", "Record        nowhere.json")
    assert any("is not found: nowhere.json" in x for x in case.check(t, s, c))


def test_the_closing_the_difficulties_and_the_years(tmp_path):
    body = FULL + "\n\n## The series\n\nThe series is integrated of order one."
    c, s = _case(tmp_path, body)
    t = open(c).read().replace("Purpose       x", "Purpose       forecasting")
    f = case.check(t, s, c)
    assert any("does not say what the model implies for the forecasts" in x for x in f)
    assert any("no paragraph of the defects" in x for x in f)
    ok = t.replace("integrated of order one.", "integrated of order one. For the "
                   "forecasts the profile is fixed.\n\nNo defect remains.")
    assert not any("closing" in x for x in case.check(ok, s, c))
    assert any("not in the closed list" in x and "my-own" in x for x in case.check(
        t.replace("calendar-effect", "calendar-effect, my-own, proposed: other"), s, c))
    assert "calendar-effect" in case.difficulties()
    # in an annual series its years are dates, not numbers of the argument
    years = " ".join(f"In {y} it falls." for y in range(1700, 1716))
    monthly = "# D\n\n" + HEAD + "In DX.1 it holds. " + years + "\n\n## Key to the record\n"
    assert any("numbers in one paragraph" in x for x in case.check(monthly))
    assert not any("numbers in one paragraph" in x for x in case.check(
        monthly.replace("Frequency     x", "Frequency     annual")))


def test_the_dossier_lists_the_sheet_of_each_model(tmp_path):
    g = {"series": "D", "entries": [
        {"version": 1, "name": "m00", "inp_path": "/x/D.inp", "status": "adopted",
         "timestamp": "2026-01-02T10:00:00", "out_path": os.path.join(D, "D.out")},
        {"version": 2, "name": "m01", "inp_path": "/x/E.inp", "out_path": "gone.out"}]}
    p = tmp_path / "guion.json"
    p.write_text(json.dumps(g))
    t = case.dossier(str(p))
    assert "the last entry of the guion is of 2026-01-02T10:00:00" in t
    assert "    sheet: residuals beyond three standard deviations: 2: 11/2007" in t
    assert "    sheet: acf (bands +-0.136, 39 lags): outside at lag 5 (-0.150)" in t
    assert "    sheet: its text output is not read (gone.out)" in t


def test_what_version_2_asks_of_the_form(tmp_path):
    base = ("# D\n\n" + HEAD + "In DX.1 it holds.\n\n## Key to the record\n")
    assert case.check(base) == []
    f = case.check(base.replace("Purpose       x", "Purpose       forecasting"))
    assert f == ['the purpose is forecasting and there is no section "Forecasting"']
    f = case.check(base.replace("Purpose       x", "Purpose       a system with X"))
    assert f == ['the purpose is a system and there is no section "Handover to the '
                 'system"', "the case does not say what reopens it"]
    f = case.check(base.replace("Purpose       x", "Purpose       description"))
    assert f == ["the case does not say what reopens it"]
    assert case.check(base.replace("Purpose       x", "Purpose       description")
                      .replace("it holds.", "it holds. A new source reopens it.")) == []
    assert any(x.startswith("Q(33): Q is written with its lag") for x in case.check(
        base.replace("it holds.", "Q(33) = 37.5.")))
    assert any("4 difficulties in the header: at most three" in x for x in case.check(
        base.replace("calendar-effect", "calendar-effect, sample-break, "
                     "variance-break, flash-revision")))
    assert any("the header says protocol 1; the protocol installed is version 2" in x
               for x in case.check(base.replace("Protocol      2", "Protocol      1")))
    # the three states of a source
    fact = base.replace("it holds.", "It coincides with the X Act.")
    assert any("an external fact" in x for x in case.check(fact))
    for b in ("[source: X, 2020]", "[source found, not verified: X, 2020]",
              "[source verified by A, 1 Dec 2026: X, 2020]", "[MISSING: source]"):
        got = case.check(fact.replace("Act.", "Act " + b + "."))
        assert not any("an external fact" in x for x in got), b
    # the length: 2,000, and 2,500 with two samples or an alternative
    long = base.replace("it holds.", "word " * 2100)
    assert any("2500 only with two samples" in x for x in case.check(long))
    two = long.replace("Sample        x", "Samples       1-2 (DX.1); 1-3 (DX.1)")
    assert not any("words of prose" in x for x in case.check(two))
    assert any("as this one" in x for x in case.check(two.replace("word " * 2100,
                                                                   "word " * 2600)))
