"""The files of the Python ports are read like those of the C engines."""
import dataclasses
import os

import pytest

from janus_tseries import read_reports

D = os.path.join(os.path.dirname(__file__), "data")


def _content(*path):
    return [{k: v for k, v in dataclasses.asdict(r).items() if k not in ("path", "text")}
            for r in read_reports(os.path.join(D, *path))]


@pytest.mark.parametrize("c, port", [
    (("engines", "drvarma_IPC_ES_FR_O240.out"), "drvarma_py_IPC_ES_FR_O240.out"),
    (("engines", "drtran_IPC_ES_FR_O240.out"), "drtran_py_IPC_ES_FR_O240.out"),
    (("ports", "drvec_c_mm_O55.out"), "drvec_py_mm_O55.out"),
    (("fuf", "FR_CPI.fuf.out"), "fuf_py_FR_CPI.fuf.out"),
])
def test_the_report_of_the_port_is_the_report_of_the_c(c, port):
    """Same series, in the same order, the same origin and every line with
    the same numbers, to the four decimals the table writes."""
    ours, theirs = _content("ports", port), _content(*c)
    assert ours and len(ours) == len(theirs)
    assert ours == theirs
