"""The VaR & ES page runs on saved prices, reacts to the weights and window, and builds its PDF."""
from pathlib import Path

from streamlit.testing.v1 import AppTest

PAGE = str(Path(__file__).resolve().parents[1] / "pages" / "5_VaR_and_ES_Backtesting.py")


def test_page_reacts_and_builds_pdf(monkeypatch):
    monkeypatch.setenv("VAR_DEMO", "1")
    at = AppTest.from_file(PAGE, default_timeout=120).run()
    assert not at.exception
    base = at.metric[0].value
    at.number_input(key="w_GLD").set_value(50).run()
    assert not at.exception and at.metric[0].value != base
    at.select_slider(key="window").set_value(250).run()
    at.radio(key="span").set_value("Since 2009").run()
    at.button(key="make_pdf").click().run()
    assert not at.exception
