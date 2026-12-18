import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from config import Settings  # noqa: E402
from core.mock_llm import MockLLM  # noqa: E402
from core.simulation_engine import SimulationEngine  # noqa: E402
from database.storage import Storage  # noqa: E402


@pytest.fixture(autouse=True)
def _no_real_api(monkeypatch):
    """Testler asla gerçek Gemini API'sine gitmez."""
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)


@pytest.fixture
def storage(tmp_path):
    return Storage(tmp_path / "test.db")


@pytest.fixture
def make_engine(storage):
    def _make(faults=None, mode="test"):
        s = Settings()
        s.mode = mode
        return SimulationEngine(s, storage=storage, llm=MockLLM(mode, faults=faults))
    return _make


@pytest.fixture
def engine(make_engine):
    return make_engine()
