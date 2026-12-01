"""The archive of a service and the record of its own errors."""
import os
import shutil

import pytest

from janus_tseries import archive_reports, read_archive, read_reports, read_service
from janus_tseries import mcp_server as M

D = os.path.join(os.path.dirname(__file__), "data", "archive")


def _fill(root, kinds=("pt", "mo"), origins=range(200, 208)):
    for g in origins:
        for k in kinds:
            archive_reports(root, read_reports(os.path.join(D, f"{k}{g}.out")))


def test_a_report_is_kept_as_the_engine_wrote_it(tmp_path):
    src = os.path.join(D, "pt200.out")
    done = archive_reports(str(tmp_path), read_reports(src))
    assert done == [("WTI", "9/2018", True), ("IPC_ES", "9/2018", True)]
    kept = (tmp_path / "WTI" / "2018-09.out").read_text() \
        + (tmp_path / "IPC_ES" / "2018-09.out").read_text()
    assert kept == open(src).read()
    # an annual origin has no period in its name
    mink = os.path.join(D, "..", "fuf", "MINK_m01_anual.out")
    archive_reports(str(tmp_path), read_reports(mink))
    assert (tmp_path / "MINK" / "1911.out").exists()


def test_what_is_on_record_is_never_rewritten(tmp_path):
    reps = read_reports(os.path.join(D, "pt200.out"))
    archive_reports(str(tmp_path), reps)
    # the same again: left as it is
    assert [n for _, _, n in archive_reports(str(tmp_path), reps)] == [False, False]
    # another forecast from the same origin: refused, and nothing is written
    other = read_reports(os.path.join(D, "pt201.out"))
    other[0].origin = reps[0].origin                     # WTI, as if from 9/2018
    before = (tmp_path / "WTI" / "2018-09.out").read_text()
    with pytest.raises(ValueError, match="already on record and different"):
        archive_reports(str(tmp_path), other)
    assert (tmp_path / "WTI" / "2018-09.out").read_text() == before
    assert not (tmp_path / "IPC_ES" / "2018-10.out").exists()


def test_the_record_is_each_forecast_against_the_datum_that_came(tmp_path):
    _fill(str(tmp_path))
    arc = read_archive(str(tmp_path))
    assert sorted(arc.reports) == ["FF", "GS1", "IPC_ES", "WTI"]
    assert [r.origin.strip() for r in arc.reports["WTI"]][:2] == ["9/2018", "10/2018"]
    for name, log in (("IPC_ES", True), ("WTI", True), ("GS1", False), ("FF", False)):
        rec = arc.record(name)
        assert rec.log is log and rec.origins == 8
        # eight origins, six ahead: 7 one-step forecasts met their datum, 2 six-step
        assert [(h.horizon, h.n) for h in rec.horizons()] == [
            (1, 7), (2, 6), (3, 5), (4, 4), (5, 3), (6, 2)]
        # one step ahead it is the ERR the engine writes in the next report
        err = {l.date.strip(): l.err for r in arc.reports[name] for l in r.observed}
        one = [o for o in rec.outcomes if o.horizon == 1]
        assert len(one) == 7
        for o in one:
            assert o.err == pytest.approx(err[o.date], abs=2e-4)
    h1 = arc.record("WTI").horizons()[0]
    assert (h1.beyond, round(h1.ratio, 2)) == (1, 1.43)
    t = arc.record("WTI").table().splitlines()
    assert t[0] == "RECORD OF THE SERVICE: WTI"
    assert "per cent (logarithms)" in t[1]
    assert "units of the series" in arc.record("FF").table()


def test_one_origin_on_record_has_met_no_datum(tmp_path):
    _fill(str(tmp_path), origins=[200])
    rec = read_archive(str(tmp_path)).record("WTI")
    assert rec.outcomes == [] and "has met its datum yet" in rec.table()


def test_what_an_archive_cannot_be(tmp_path):
    with pytest.raises(ValueError, match="not an archive"):
        read_archive(str(tmp_path / "none"))
    with pytest.raises(ValueError, match="no report on record"):
        read_archive(str(tmp_path))
    _fill(str(tmp_path), kinds=("pt",), origins=[200, 201])
    with pytest.raises(ValueError, match="no 'FF' on record"):
        read_archive(str(tmp_path)).record("FF")
    # a file that is not the report its name says
    shutil.copy(tmp_path / "WTI" / "2018-09.out", tmp_path / "WTI" / "2018-12.out")
    with pytest.raises(ValueError, match="not the report of WTI"):
        read_archive(str(tmp_path))


def _registry(tmp_path, g, wti=None, archive="archive = 'kept'\n"):
    """A service of two series: IPC_ES from the origin g, WTI from `wti`."""
    p = tmp_path / "s.toml"
    es = os.path.join(D, f"pt{g}.out")
    oil = os.path.join(D, f"pt{g if wti is None else wti}.out")
    p.write_text(f"name = 'Prices'\n{archive}[[chapter]]\ntitle = 'P'\n"
                 f"[[chapter.series]]\nout = '{es}'\nseries = 'IPC_ES'\n"
                 f"[[chapter]]\ntitle = 'Oil'\n"
                 f"[[chapter.series]]\nout = '{oil}'\nseries = 'WTI'\ntitle = 'Crude'\n")
    return str(p)


def test_a_service_archives_its_origin_and_its_bulletin(tmp_path):
    for g in (200, 201, 202):
        svc = read_service(_registry(tmp_path, g))
        done = svc.archive()
        assert [n for _, _, n in done.series] == [True, True]
        assert [state for _, state in done.bulletins] == ["kept"]
    kept = tmp_path / "kept"
    assert sorted(os.listdir(kept)) == ["IPC_ES", "WTI", "bulletins"]
    at = svc.at("11/2018")
    assert at.complete and at.period == "11/2018"
    assert (kept / "bulletins" / "2018-11.txt").read_text() == at.bulletin() + "\n"
    assert at.bulletin().splitlines()[2:4] == ["Forecast origin: 11/2018", ""]
    assert read_archive(str(kept)).record("WTI").horizons()[0].n == 2
    with pytest.raises(ValueError, match="no archive"):
        read_service(_registry(tmp_path, 200, archive="")).archive()


def test_the_figures_of_a_period_arrive_on_different_days(tmp_path):
    def arrive(g, wti):
        return read_service(_registry(tmp_path, g, wti)).archive().bulletins
    assert arrive(200, 200) == [("9/2018", "kept")]
    # the CPI of October arrives; oil has not
    assert arrive(201, 200) == [("9/2018", "already on record"),
                                ("10/2018", "partial: 1 of 2 series")]
    # and the CPI of November arrives BEFORE the oil of October
    assert arrive(202, 200) == [("9/2018", "already on record"),
                                ("11/2018", "partial: 1 of 2 series")]
    assert not (tmp_path / "kept" / "bulletins" / "2018-10.txt").exists()
    svc = read_service(_registry(tmp_path, 202, 200))
    part = svc.at("10/2018")
    assert not part.complete and part.missing == [("Oil", "Crude", "9/2018")]
    b = part.bulletin().splitlines()
    assert b[2:5] == ["Forecast origin: 10/2018",
                      "PARTIAL: 1 of 2 series have their figure of 10/2018. "
                      "Still to come:",
                      "  Oil: Crude (on record up to 9/2018)"]
    assert "TRACKING: P" in b and "TRACKING: Oil" not in b
    # the oil of October arrives: its bulletin closes, though the CPI is ahead
    assert arrive(202, 201) == [("10/2018", "kept"),
                                ("11/2018", "partial: 1 of 2 series")]
    whole = (tmp_path / "kept" / "bulletins" / "2018-10.txt").read_text()
    assert "PARTIAL" not in whole and "TRACKING: Oil" in whole
    # the bulletin of a period is the one issued first
    (tmp_path / "kept" / "bulletins" / "2018-10.txt").write_text("as issued\n")
    assert arrive(202, 201)[0] == ("10/2018", "already on record")
    assert (tmp_path / "kept" / "bulletins" / "2018-10.txt").read_text() == "as issued\n"
    # a period with nothing on record
    none = svc.at("1/2030")
    assert none.chapters == [] and len(none.missing) == 2
    with pytest.raises(ValueError):
        svc.at("soon")


def test_the_tools(tmp_path):
    out = M.archive_service(_registry(tmp_path, 200))
    assert out.splitlines()[0].startswith("2 on record now, 0 already there")
    assert "IPC_ES from 9/2018: new" in out
    assert out.splitlines()[-1] == "Bulletin of 9/2018: kept"
    again = M.archive_service(_registry(tmp_path, 200))
    assert "already on record" in again
    assert again.splitlines()[-1] == "Bulletin of 9/2018: already on record"
    out = M.archive_service(_registry(tmp_path, 201, 200))
    assert out.splitlines()[-1] == "Bulletin of 10/2018: partial: 1 of 2 series"
    reg = _registry(tmp_path, 201, 200)
    assert "PARTIAL: 1 of 2 series" in M.service_bulletin(reg, period="10/2018")
    assert "PARTIAL" not in M.service_bulletin(reg, period="9/2018")
    assert "do NOT share one origin" in M.service_bulletin(reg)
    assert M.service_bulletin(reg, period="1/2030").startswith("NOT READ: no series")
    kept = str(tmp_path / "kept")
    both = M.service_record(kept)
    assert both.count("RECORD OF THE SERVICE") == 2
    assert M.service_record(kept, "WTI").count("RECORD OF THE SERVICE") == 1
    assert M.service_record(kept, "Z").startswith("NOT READ: ")
    assert M.archive_service(_registry(tmp_path, 200, archive="")).startswith(
        "NOT ARCHIVED: no archive")
    assert M.archive_service(_registry(tmp_path, 202), str(tmp_path / "other")
                             ).startswith("2 on record now")


def test_the_record_of_a_chapter_pools_the_series_in_standard_deviations(tmp_path):
    import math
    _fill(str(tmp_path))
    arc = read_archive(str(tmp_path))
    both = arc.pooled(["IPC_ES", "GS1", "NOT_THERE"], "Prices and rates")
    assert [r.series for r in both.records] == ["IPC_ES", "GS1"]
    z = [o.z for n in ("IPC_ES", "GS1") for o in arc.record(n).outcomes
         if o.horizon == 1]
    h, k, n, mean, rms, beyond = both.horizons()[0]
    assert (h, k, n) == (1, 2, 14)              # a series in logs with one in levels
    assert mean == pytest.approx(sum(z) / 14)
    assert rms == pytest.approx(math.sqrt(sum(x * x for x in z) / 14))
    assert beyond == sum(abs(x) > 2 for x in z)
    t = both.table().splitlines()
    assert t[0] == "RECORD OF THE SERVICE: Prices and rates"
    assert t[1].startswith("2 series together.")
    assert len(t) == 6 + 6                      # heading and six horizons


def test_the_record_of_a_service_by_chapter_and_whole(tmp_path):
    for g in range(200, 208):
        read_service(_registry(tmp_path, g)).archive()
    reg = _registry(tmp_path, 207)
    svc = read_service(reg)
    # two chapters of one series each: only the whole service is pooled
    whole, = svc.record()
    assert whole.name == "Prices" and len(whole.records) == 2
    out = M.service_record(registry=reg)
    heads = [l for l in out.splitlines() if l.startswith("RECORD OF THE SERVICE")]
    assert heads == ["RECORD OF THE SERVICE: IPC_ES", "RECORD OF THE SERVICE: WTI",
                     "RECORD OF THE SERVICE: Prices"]          # registry's order
    assert M.service_record(registry=reg, series="WTI").count("RECORD OF") == 1
    assert M.service_record(registry="nowhere.toml").startswith("NOT READ")
