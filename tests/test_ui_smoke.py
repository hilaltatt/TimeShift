"""Arayüz duman testi (Streamlit AppTest, Test Mode, API çağrısı yok)."""
import os
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
HARNESS = '''
import sys, importlib, streamlit as st
sys.path.insert(0, r"{root}")
from ui.components.common import load_css
from ui.components.session import init_state
load_css(); init_state()
importlib.import_module("ui.pages." + st.session_state["_page"]).render()
'''


@pytest.fixture
def harness(tmp_path, monkeypatch):
    monkeypatch.setenv("TIMESHIFT_DB", str(tmp_path / "ui.db"))
    monkeypatch.setenv("TIMESHIFT_MODE", "test")
    p = tmp_path / "harness.py"
    p.write_text(HARNESS.format(root=ROOT), encoding="utf-8")

    def run(page, **state):
        at = AppTest.from_file(str(p), default_timeout=60)
        at.session_state["_page"] = page
        for k, v in state.items():
            at.session_state[k] = v
        return at.run()
    return run


def test_app_entry_runs(tmp_path, monkeypatch):
    monkeypatch.setenv("TIMESHIFT_DB", str(tmp_path / "a.db"))
    monkeypatch.setenv("TIMESHIFT_MODE", "test")
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    assert not at.exception


def test_full_user_flow(harness):
    for page in ["home", "archive", "simulator", "analysis", "causal_map", "my_timelines", "ai_lab", "about"]:
        assert not harness(page).exception, page
    at = harness("simulator", event_id="fall_of_constantinople")
    at.text_area[0].input("Venedik donanması zamanında yetişir")
    next(b for b in at.button if "Değiştir" in b.label).click()
    at.run()
    assert not at.exception and at.session_state["node_id"]
    state = {k: at.session_state[k] for k in ("sim_id", "node_id", "event_id")}
    for page in ["simulator", "analysis", "causal_map", "my_timelines", "ai_lab"]:
        a = harness(page, **state)
        assert not a.exception, page
