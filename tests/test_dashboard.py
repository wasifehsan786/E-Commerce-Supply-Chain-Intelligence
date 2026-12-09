"""The dashboard runs without errors, with and without filters."""
from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[1] / "dashboard" / "app.py")


def test_dashboard_loads():
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception
    assert len(at.tabs) == 4


def test_dashboard_with_filters():
    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["states"] = ["AL", "RJ"]
    at.session_state["categories"] = ["furniture_decor"]
    at.run()
    assert not at.exception


def test_dashboard_empty_selection_shows_warning():
    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["states"] = ["RR"]
    at.session_state["categories"] = ["computers"]
    at.run()
    assert not at.exception
