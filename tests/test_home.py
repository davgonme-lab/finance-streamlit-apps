"""The home page renders and links only to pages that exist."""
from pathlib import Path

from streamlit.testing.v1 import AppTest

from shared.ui import ROOT, available_apps


def test_home_runs():
    at = AppTest.from_file(str(ROOT / "Home.py"), default_timeout=60).run()
    assert not at.exception


def test_every_page_is_listed_with_a_title_and_summary():
    apps = available_apps()
    assert len(apps) == len(list((ROOT / "pages").glob("*.py")))
    assert all(Path(ROOT / a["page"]).exists() and a["title"] and len(a["summary"]) > 40 for a in apps)
