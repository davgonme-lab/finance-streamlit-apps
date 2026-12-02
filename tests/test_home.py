"""The home page renders and links only to pages that exist."""
from pathlib import Path

from streamlit.testing.v1 import AppTest

from shared.ui import ROOT, available_apps


def test_home_runs():
    at = AppTest.from_file(str(ROOT / "Home.py"), default_timeout=60).run()
    assert not at.exception


def test_registry_points_to_real_files():
    assert all(Path(ROOT / a["page"]).exists() for a in available_apps())
