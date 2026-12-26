"""The IRB Capital Calculator page: one exposure, the three portfolio sources, a shock and the PDF."""
from pathlib import Path

from streamlit.testing.v1 import AppTest

PAGE = str(Path(__file__).resolve().parents[1] / "pages" / "4_IRB_Capital_Calculator.py")


def test_worked_example_on_screen():
    at = AppTest.from_file(PAGE, default_timeout=120).run()
    assert not at.exception
    assert at.metric[1].value == "USD 923,168"


def test_portfolios_shock_and_pdf():
    at = AppTest.from_file(PAGE, default_timeout=120).run()
    base = at.metric[5].value
    at.slider(key="pd_mult").set_value(2.0).run()
    assert not at.exception and at.metric[5].value != base
    for src in ["Consumer book, 12 rating grades", "Upload a CSV"]:
        at.radio(key="src").set_value(src).run()
        assert not at.exception
    at.button(key="make_pdf").click().run()
    assert not at.exception
