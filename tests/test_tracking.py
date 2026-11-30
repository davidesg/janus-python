"""Tracking: each new datum against the standard deviation of its forecast."""
import os

import pytest

from janus_tseries import read_reports, track, tracking

D = os.path.join(os.path.dirname(__file__), "data")


def reps(*path):
    return read_reports(os.path.join(D, *path))


def test_the_last_datum_over_its_one_step_sd():
    t = track(reps("fuf", "IPC_ES_m02.out")[0])
    assert (t.series, t.origin, t.sd) == ("IPC_ES", "11/2023", 0.2462)
    assert len(t.data) == 25
    assert (t.last.date, t.last.err) == ("11/2023", -0.5780)
    assert t.last.z == pytest.approx(-0.5780 / 0.2462)
    assert t.last.abnormal() and not t.last.abnormal(2.5)
    assert [d.date for d in t.abnormal()] == ["9/2022", "6/2023", "11/2023"]


def test_annual_data():
    t = track(reps("fuf", "MINK_m01_anual.out")[0])
    assert (t.sd, t.last.date, t.last.err) == (26.0219, "1911", -3.2422)
    assert [d.date for d in t.abnormal()] == ["1908"]


def test_a_system_gives_one_track_per_series():
    """drvarma with the origin moved (-estwin 216 -O 240): true forecasts."""
    k = tracking(reps("engines", "drvarma_IPC_ES_FR_O240.out"), "Prices",
                 titles={"IPC_ES": "CPI, Spain"})
    assert [t.series for t in k.tracks] == ["IPC_ES", "IPC_FR"]
    es, fr = k.tracks
    assert (es.sd, es.last.err) == (0.2503, 1.1065)
    assert es.last.z == pytest.approx(4.4207, abs=1e-4)
    assert [t.series for t in k.abnormal()] == ["IPC_ES"]
    t = k.table().splitlines()
    assert t[0] == "TRACKING: Prices"
    assert t[5].split() == ["CPI,", "Spain", "12/2021", "1.1065", "0.2503", "4.42", "*",
                            "2", "of", "6", "9/2021", "(+2.3)", "10/2021", "(+3.0)"]
    assert t[6].split() == ["IPC_FR", "12/2021", "-0.0291", "0.1880", "-0.15",
                            "0", "of", "6"]


def test_the_band_is_the_callers():
    k = tracking(reps("engines", "drvarma_IPC_ES_FR_O240.out"), band=5.0)
    assert k.abnormal() == []
    assert "beyond 5 SD" in k.table()


def test_drvec_is_read_the_same():
    k = tracking(reps("engines", "drvec_mm_q1_O50.out"))
    assert [(t.series, t.last.abnormal()) for t in k.tracks] == [
        ("muskrat", False), ("mink", True)]


def test_many_data_beyond_the_band_are_an_episode_not_a_signal():
    """Two of six beyond 2 SD: a calibrated model shows that with p = 0.03;
    three of six, with p = 0.0017."""
    from janus_tseries.tracking import Datum, Track, Tracking
    def tr(zs):
        return Track("Y", "1/2000", 1.0, [Datum(f"{i + 1}/2000", z, z) for i, z in enumerate(zs)])
    assert tr([0, 0, 0, 0, 0, 3]).calibrated()          # one signal is a signal
    assert tr([0, 3, 0, 0, 0, 3]).calibrated()
    bad = tr([0, 3, -3, 0, 0, 3])
    assert not bad.calibrated() and bad.calibrated(band=3.5)
    k = Tracking("", [bad])
    assert k.uncalibrated() == [bad]
    assert k.table().splitlines()[-1] == (
        "TOO MANY: Y has 3 of 6 data beyond 2 SD, where its model announces 0.3 "
        "(2000: 3 of 6): an episode to intervene or a re-estimation pending.")


def test_the_real_cases_are_calibrated_or_not():
    k = tracking(reps("engines", "drvarma_IPC_ES_FR_O240.out"))
    assert [t.series for t in k.uncalibrated()] == ["IPC_ES"]      # 3 of 7
    assert tracking(reps("fuf", "FR_CPI.fuf.out")).uncalibrated() == []


def _history(zs_by_year):
    from janus_tseries import Evaluation, Row, track_history
    rows, o = [], 0
    for zs in zs_by_year:
        for z in zs:
            o += 1                       # origin o forecasts observation o + 1
            rows.append(Row("Y", o, 1, 100.0 + z, 100.0))
    # observation 1 is 12/1999, so observation o + 1 falls in month o of 2000...
    return track_history(Evaluation(rows), "Y", 1.0, (1999, 12), 12, log=False)


def test_the_history_tells_an_episode_that_closed():
    quiet, storm = [0.0] * 12, [3.0, -3.0, 0.0, 3.0] * 3
    t = _history([quiet, storm, storm, quiet, quiet])
    assert (t.data[0].date, t.data[-1].date) == ("1/2000", "12/2004")
    assert t.by_year() == [(2000, 0, 12), (2001, 9, 12), (2002, 9, 12),
                           (2003, 0, 12), (2004, 0, 12)]
    h = t.history().splitlines()
    assert h[4].split() == ["2000", "0", "12", "0.5"]
    assert h[5].split() == ["2001", "9", "12", "0.5", "*"]
    assert h[-1].startswith("Too many in 2001-2002; it has closed since")


def test_the_history_tells_one_that_has_not():
    quiet, storm = [0.0] * 12, [3.0, -3.0, 0.0, 3.0] * 3
    assert "has NOT closed" in _history([quiet, storm, quiet, storm]).history()
    assert "has NOT closed" in _history([quiet, storm, storm, quiet]).history()
    assert _history([quiet, quiet]).history().endswith(
        "No year has more than the model announces.")


def test_in_logarithms_the_error_is_the_log_difference_in_per_cent():
    import math
    from janus_tseries import Evaluation, Row, track_history
    t = track_history(Evaluation([Row("Y", 5, 1, 102.0, 100.0), Row("Y", 5, 2, 9.0, 1.0)]),
                      "Y", 0.5, (2002, 1))
    (d,) = t.data
    assert d.date == "6/2002" and d.err == pytest.approx(100 * math.log(1.02))
    assert d.z == pytest.approx(d.err / 0.5)
