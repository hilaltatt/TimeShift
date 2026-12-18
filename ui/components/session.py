"""Oturum durumu ve motor erişimi."""
from __future__ import annotations

import streamlit as st

from config import Settings, get_api_key
from core.llm_client import LLMError
from core.simulation_engine import SimulationEngine

MODE_LABELS = {"live": "Live · Gemini", "demo": "Demo · örnek kayıt", "test": "Test · MockLLM"}


def init_state() -> None:
    defaults = {
        "mode": Settings().mode,
        "sim_id": None,
        "node_id": None,
        "event_id": None,
        "last_result": None,
        "archive_query": "",
    }
    for k, v in defaults.items():
        st.session_state.setdefault(k, v)


def _reload_env() -> str:
    """.env her çalıştırmada yeniden okunur; model değişikliği Streamlit'i yeniden başlatmadan geçerli olur."""
    try:
        from dotenv import load_dotenv
        from config import ROOT
        load_dotenv(ROOT / ".env", override=True)
    except ImportError:
        pass
    return Settings().gemini_model


@st.cache_resource(show_spinner=False)
def _engine(mode: str, model: str) -> SimulationEngine:
    s = Settings()
    s.mode = mode
    eng = SimulationEngine(s)
    _ = eng.llm  # live modda anahtar/model hatası burada ortaya çıkar
    return eng


def get_engine() -> tuple[SimulationEngine | None, str | None]:
    mode = st.session_state.get("mode", "demo")
    try:
        return _engine(mode, _reload_env()), None
    except LLMError as exc:
        return None, getattr(exc, "user_message", str(exc)) + f" ({str(exc)[:160]})"


def live_available() -> tuple[bool, str]:
    s = Settings()
    if not get_api_key():
        return False, "GEMINI_API_KEY yok"
    if not s.gemini_model:
        return False, "GEMINI_MODEL tanımlı değil"
    return True, s.gemini_model


def current_tree(engine: SimulationEngine):
    sim = st.session_state.get("sim_id")
    if not sim or not engine.storage.get_simulation(sim):
        return None
    return engine.load_tree(sim)


def open_simulation(sim_id: str, node_id: str | None = None, event_id: str | None = None) -> None:
    st.session_state.sim_id = sim_id
    st.session_state.node_id = node_id
    st.session_state.event_id = event_id
    st.session_state.last_result = None
