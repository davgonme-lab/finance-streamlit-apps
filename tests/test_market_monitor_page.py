"""The Live Market Monitor page runs on saved data, switches instrument and builds its PDF snapshot."""
from pathlib import Path

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
PAGE = str(ROOT / "pages" / "3_Live_Market_Monitor.py")


def test_page_runs_on_saved_data(monkeypatch):
    monkeypatch.setenv("MONITOR_DEMO", "1")
    at = AppTest.from_file(PAGE, default_timeout=120).run()
    assert not at.exception
    assert len(at.metric) == 8
    at.selectbox(key="ticker").set_value("EURUSD=X").run()
    assert not at.exception


def test_pdf_snapshot_builds(monkeypatch):
    monkeypatch.setenv("MONITOR_DEMO", "1")
    at = AppTest.from_file(PAGE, default_timeout=120).run()
    at.button(key="make_pdf").click().run()
    assert not at.exception
