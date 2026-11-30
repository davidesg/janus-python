"""The summary table of a chapter: Treadway's figure 2, from fuf's table."""
import os

import pytest

from janus_tseries import p_plus, read_reports, summary, summary_row
from janus_tseries.summary import frequency

D = os.path.join(os.path.dirname(__file__), "data", "fuf")


def rep(name):
    return read_reports(os.path.join(D, name + ".out"))[0]


# The six lines of figure 2 of the article (Journal of Forecasting 13, 1994,
# p. 147): last December observed, this December forecast, its SD, P+ printed.
@pytest.mark.parametrize("last, forecast, sd, printed", [
    (-75.3, 11.4, 19.2, 99),
    (-10.0, -0.5, 4.8, 98),
    (-6.5, -7.4, 6.2, 44),
    (-2.4, 33.8, 6.6, 99),
    (37.6, 69.2, 11.1, 99),
    (-94.1, -83.6, 11.9, 81),
])
def test_p_plus_is_the_one_of_the_article(last, forecast, sd, printed):
    assert p_plus(forecast, last, sd) == printed


def test_p_plus_is_never_a_certainty():
    assert p_plus(100.0, 0.0, 1.0) == 99
    assert p_plus(-100.0, 0.0, 1.0) == 1
    assert p_plus(3.0, 3.0, 0.5) == 50
    with pytest.raises(ValueError):
        p_plus(1.0, 0.0, 0.0)


def test_the_frequency_is_read_from_the_dates():
    assert frequency(rep("IPC_ES_m02")) == 12
    assert frequency(rep("MINK_m01_anual")) == 1


def test_origin_in_december():
    r = summary_row(rep("FR_CPI.fuf"))
    assert (r.series, r.origin) == ("FR_CPI", "12/2019")
    assert (r.last.year, r.last.value, r.last.sd) == (2019, 1.1853, None)
    assert [(e.year, e.value, e.sd) for e in r.ahead] == [
        (2020, 1.2515, 0.6402), (2021, 1.2635, 0.6507)]
    assert r.p_plus == 54               # Phi((1.2515 - 1.1853) / 0.6402) = 0.541


def test_origin_in_november_the_first_december_is_a_forecast():
    r = summary_row(rep("IPC_ES_m02"))
    assert (r.last.year, r.last.value) == (2022, 5.1655)
    assert [(e.year, e.value, e.sd) for e in r.ahead] == [
        (2023, 2.6605, 0.2462), (2024, 1.5186, 1.3364)]
    assert r.p_plus == 1                # ten standard deviations below


def test_one_year_of_horizon_has_one_end_of_year():
    r = summary_row(rep("forecast_RIPC.2"))
    assert (r.last.year, r.last.value) == (2007, -0.7344)
    assert [(e.year, e.value, e.sd) for e in r.ahead] == [(2008, 1.4278, 1.0751)]
    assert r.p_plus == 98               # Phi(2.01)


def test_annual_data_every_line_is_an_end_of_year():
    r = summary_row(rep("MINK_m01_anual"))
    assert (r.last.year, r.last.value) == (1911, 41.5391)
    assert [(e.year, e.value, e.sd) for e in r.ahead] == [
        (1912, 48.3815, 26.0219), (1913, 35.0597, 26.5261)]
    assert r.p_plus == 60               # Phi(0.263)


def test_the_table():
    s = summary([rep("FR_CPI.fuf"), rep("IPC_ES_m02")], chapter="Prices",
                titles={"IPC_ES": "CPI, Spain"}, comments={"IPC_ES": "S3/2020 -1.2"})
    t = s.table().splitlines()
    assert t[0] == "SUMMARY: Prices"
    assert t[4].split() == ["SERIES", "ORIGIN", "2019", "2020", "2021", "2022",
                            "2023", "2024", "P+", "COMMENTS"]
    assert t[6].split() == ["FR_CPI", "12/2019", "1.19", "1.25", "(0.64)", "1.26",
                            "(0.65)", "-", "-", "-", "54"]
    assert t[7].split() == ["CPI,", "Spain", "11/2023", "-", "-", "-", "5.17", "2.66",
                            "(0.25)", "1.52", "(1.34)", "1", "S3/2020", "-1.2"]
