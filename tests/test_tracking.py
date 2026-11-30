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


def test_many_data_beyond_the_band_is_the_model_not_the_economy():
    """Two of six beyond 2 SD: a calibrated model shows that with p = 0.03;
    three of six, with p = 0.0017."""
    from janus_tseries.tracking import Datum, Track, Tracking
    def tr(zs):
        return Track("Y", "1/2000", 1.0, [Datum(str(i), z, z) for i, z in enumerate(zs)])
    assert tr([0, 0, 0, 0, 0, 3]).calibrated()          # one signal is a signal
    assert tr([0, 3, 0, 0, 0, 3]).calibrated()
    bad = tr([0, 3, -3, 0, 0, 3])
    assert not bad.calibrated() and bad.calibrated(band=3.5)
    k = Tracking("", [bad])
    assert k.uncalibrated() == [bad]
    assert k.table().splitlines()[-1].startswith(
        "OUT OF CALIBRATION: Y has 3 of 6 data beyond 2 SD, where its model announces 0.3")


def test_the_real_cases_are_calibrated_or_not():
    k = tracking(reps("engines", "drvarma_IPC_ES_FR_O240.out"))
    assert [t.series for t in k.uncalibrated()] == ["IPC_ES"]      # 3 of 7
    assert tracking(reps("fuf", "FR_CPI.fuf.out")).uncalibrated() == []
