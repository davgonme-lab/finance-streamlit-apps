"""The FX Forward Calculator page renders, reacts to a curve shift and switches to EUR/COP."""
from pathlib import Path

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]


def test_page_runs_and_reacts():
    at = AppTest.from_file(str(ROOT / "pages" / "2_FX_Forward_Calculator.py"), default_timeout=120).run()
    assert not at.exception
    base = at.metric[1].value
    at.slider(key="shift_cop").set_value(100).run()
    assert not at.exception and at.metric[1].value != base
    at.radio(key="pair").set_value("EUR/COP").run()
    assert not at.exception


def test_about_section_is_present():
    at = AppTest.from_file(str(ROOT / "pages" / "2_FX_Forward_Calculator.py"), default_timeout=120).run()
    assert any(e.label == "About this app" for e in at.expander)


def test_pdf_quote_builds_for_both_pairs():
    at = AppTest.from_file(str(ROOT / "pages" / "2_FX_Forward_Calculator.py"), default_timeout=120).run()
    at.button(key="make_pdf").click().run()
    assert not at.exception
    at.radio(key="pair").set_value("EUR/COP").run()
    at.button(key="make_pdf").click().run()
    assert not at.exception
