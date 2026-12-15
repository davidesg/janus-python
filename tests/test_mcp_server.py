"""The tools of the server, called as functions (no `mcp` needed)."""
import os

from janus_tseries.mcp_server import compare_forecasts, forecast_report

D = os.path.join(os.path.dirname(__file__), "data")


def test_compare_forecasts_gives_the_table_and_the_verdict():
    t = compare_forecasts(os.path.join(D, "fcomp", "airline_uni.csv"),
                          os.path.join(D, "fcomp", "airline_wti.csv"), "CPI",
                          label_yardstick="univariate", label_model="transfer")
    assert "transfer against univariate" in t and "1.168" in t
    assert "it is not kept" in t


def test_compare_forecasts_across_engines():
    t = compare_forecasts(os.path.join(D, "engines", "drtran_IPC_ES_uni.csv"),
                          os.path.join(D, "engines", "drvarma_IPC3_diag.recursive"),
                          "IPC_ES")
    assert "24 origins in common" in t and "A stands" in t


def test_what_cannot_be_compared_is_said_not_raised():
    e = os.path.join(D, "engines", "drvec_mm_q1.recursive")
    assert compare_forecasts(e, e, "mink", "muskrat").startswith("NOT COMPARABLE")
    assert compare_forecasts("nowhere.csv", e, "mink").startswith("NOT READ")


def test_forecast_report():
    t = forecast_report(os.path.join(D, "engines", "drvec_mm_q1_O50.out"), "mink")
    assert t.startswith("mink: origin 1899, 4 ahead") and "muskrat" not in t
    assert "-0.4389" in t
    assert forecast_report("nowhere.out").startswith("NOT READ")


def test_summary_table():
    from janus_tseries.mcp_server import summary_table
    f = os.path.join(os.path.dirname(__file__), "data", "fuf")
    t = summary_table([os.path.join(f, "FR_CPI.fuf.out"),
                       os.path.join(f, "IPC_ES_m02.out")], chapter="Prices")
    assert t.startswith("```\nSUMMARY: Prices") and t.endswith("```")
    assert " 54" in t.splitlines()[7]
    assert summary_table(["nowhere.out"]).startswith("NOT READ")
    assert summary_table([]).startswith("NOT READ")


def test_tracking_table():
    from janus_tseries.mcp_server import tracking_table
    d = os.path.join(os.path.dirname(__file__), "data", "engines")
    t = tracking_table([os.path.join(d, "drvarma_IPC_ES_FR_O240.out")])
    assert t.startswith("```\nTRACKING") and " 4.42 *" in t
    assert tracking_table(["nowhere.out"]).startswith("NOT READ")
    assert tracking_table([]).startswith("NOT READ")


def test_service_bulletin():
    from janus_tseries.mcp_server import service_bulletin
    r = os.path.join(os.path.dirname(__file__), "data", "service", "prices.toml")
    t = service_bulletin(r)
    assert t.startswith("```\nA service of two chapters") and "SIGNALS: 1 last datum" in t
    assert service_bulletin("nowhere.toml").startswith("NOT READ")


def test_drvarma_alone_needs_the_data_and_takes_it():
    """Two drvarma files carry no outcome; with the data they are judged, and
    balanced every horizon has the same origins."""
    e = os.path.join(D, "engines", "drvarma_IPC3_diag.recursive")
    data = os.path.join(D, "engines", "IPC_ES.txt")
    assert compare_forecasts(e, e, "IPC_ES").startswith("NOT COMPARABLE")
    t = compare_forecasts(e, e, "IPC_ES", actuals=data, balanced=True).splitlines()
    assert t[1].endswith("24 origins in common.")
    assert t[2] == "Balanced: every horizon is judged on the same 24 origins."
    assert {l.split()[1] for l in t[5:29]} == {"24"}
    # as the engine wrote it the long horizons have fewer origins, and it says so
    u = compare_forecasts(e, e, "IPC_ES", actuals=data).splitlines()
    assert u[2].startswith("NOT balanced: each ratio is of the n forecasts of its row")
    assert "24 origins have every horizon" in u[2]


def test_compare_models():
    from janus_tseries.mcp_server import compare_models
    u = os.path.join(D, "fcomp", "airline_uni.csv")
    w = os.path.join(D, "fcomp", "airline_wti.csv")
    t = compare_models(u, {"transfer": w, "itself": u}, "CPI", "univariate")
    assert "2 models against univariate" in t
    assert "transfer: forecasts worse: it is not kept" in t
    assert "itself: not told apart" in t
    assert compare_models(u, {"x": "nowhere.csv"}, "CPI").startswith("NOT READ")


def test_tracking_history():
    from janus_tseries.mcp_server import tracking_history
    e = os.path.join(D, "engines")
    t = tracking_history(os.path.join(e, "drvarma_IPC3_diag.recursive"),
                         os.path.join(e, "drvarma_IPC_ES_FR_O240.out"), "IPC_ES", 2002,
                         actuals=os.path.join(e, "IPC_ES.txt"))
    L = t.splitlines()
    assert L[1] == "TRACKING HISTORY: IPC_ES" and "(SD 0.2503)" in L[2]
    assert [l.split()[0] for l in L[5:9]] == ["2020", "2021", "2022", "2023"]
    assert tracking_history("nowhere", "nowhere", "X", 2002).startswith("NOT READ")


def test_bulletin_page(tmp_path):
    from janus_tseries.mcp_server import bulletin_page
    t = bulletin_page(os.path.join(D, "service", "prices.toml"), str(tmp_path / "w"))
    assert t.splitlines()[0] == f"Bulletin: {tmp_path / 'w' / 'index.html'}"
    assert "3 series, 1 signal." in t
    assert (tmp_path / "w" / "keys.html").exists()
    assert bulletin_page("nowhere.toml", str(tmp_path)).startswith("NOT WRITTEN")
    assert bulletin_page(os.path.join(D, "service", "prices.toml"), str(tmp_path),
                         period="5/2026").startswith("NOT WRITTEN: no archive")
