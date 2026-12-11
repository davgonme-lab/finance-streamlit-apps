"""The Multi-Currency Bond Portfolio page renders and reacts to a curve shock."""
from pathlib import Path

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]


def test_page_runs_and_reacts_to_a_shock():
    at = AppTest.from_file(str(ROOT / "pages" / "1_Multi-Currency_Bond_Portfolio.py"), default_timeout=120).run()
    assert not at.exception
    base = at.metric[0].value
    at.slider(key="p_USD").set_value(100).run()
    assert not at.exception
    assert at.metric[0].value != base


def test_about_section_is_present():
    at = AppTest.from_file(str(ROOT / "pages" / "1_Multi-Currency_Bond_Portfolio.py"), default_timeout=120).run()
    assert any(e.label == "About this app" for e in at.expander)


def test_named_scenario_fills_the_sliders_and_the_pdf_builds():
    at = AppTest.from_file(str(ROOT / "pages" / "1_Multi-Currency_Bond_Portfolio.py"), default_timeout=120).run()
    at.selectbox(key="scenario").set_value("Bear flattener").run()
    assert not at.exception
    assert at.slider(key="p_GBP").value == 75 and at.slider(key="t_GBP").value == -75
    at.button(key="make_pdf").click().run()
    assert not at.exception
