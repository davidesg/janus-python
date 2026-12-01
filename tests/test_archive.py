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


def _registry(tmp_path, g, archive="archive = 'kept'\n"):
    p = tmp_path / "s.toml"
    out = os.path.join(D, f"pt{g}.out")
    p.write_text(f"name = 'Prices'\n{archive}[[chapter]]\ntitle = 'P'\n"
                 f"[[chapter.series]]\nout = '{out}'\nseries = 'IPC_ES'\n"
                 f"[[chapter.series]]\nout = '{out}'\nseries = 'WTI'\n")
    return str(p)


def test_a_service_archives_its_origin_and_its_bulletin(tmp_path):
    for g in (200, 201, 202):
        svc = read_service(_registry(tmp_path, g))
        assert [n for _, _, n in svc.archive()] == [True, True]
    kept = tmp_path / "kept"
    assert sorted(os.listdir(kept)) == ["IPC_ES", "WTI", "bulletins"]
    assert (kept / "bulletins" / "2018-11.txt").read_text() == svc.bulletin() + "\n"
    assert read_archive(str(kept)).record("WTI").horizons()[0].n == 2
    with pytest.raises(ValueError, match="no archive"):
        read_service(_registry(tmp_path, 200, archive="")).archive()


def test_the_tools(tmp_path):
    out = M.archive_service(_registry(tmp_path, 200))
    assert out.splitlines()[0].startswith("2 on record now, 0 already there")
    assert "IPC_ES from 9/2018: new" in out
    assert "already on record" in M.archive_service(_registry(tmp_path, 200))
    M.archive_service(_registry(tmp_path, 201))
    kept = str(tmp_path / "kept")
    both = M.service_record(kept)
    assert both.count("RECORD OF THE SERVICE") == 2
    assert M.service_record(kept, "WTI").count("RECORD OF THE SERVICE") == 1
    assert M.service_record(kept, "Z").startswith("NOT READ: ")
    assert M.archive_service(_registry(tmp_path, 200, archive="")).startswith(
        "NOT ARCHIVED: no archive")
    assert M.archive_service(_registry(tmp_path, 202), str(tmp_path / "other")
                             ).startswith("2 on record now")
