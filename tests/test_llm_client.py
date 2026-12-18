"""LLM istemcisi hata yönetimi – sahte istemciyle, gerçek API çağrısı YOK."""
import httpx
import pytest
from google.genai import errors

from config import Settings
from core.llm_client import (
    LLMOverloadedError, GeminiLLM, InvalidAPIKeyError, LLMOutputError, LLMRateLimitError, LLMTimeoutError, MissingAPIKeyError,
    ModelNotFoundError, ResponseCache, build_llm,
)
from core.quota_manager import QuotaExceededError, QuotaManager, StepBudgetExceeded
from core.schemas import CriticOutput

GOOD = '{"passed": true, "issues": [], "summary": "ok"}'


class FakeResp:
    def __init__(self, text):
        self.text = text
        self.usage_metadata = type("U", (), {"prompt_token_count": 11, "candidates_token_count": 7})()


class FakeModels:
    def __init__(self, behaviour):
        self.behaviour = list(behaviour)
        self.calls = 0

    def generate_content(self, **kw):
        self.calls += 1
        b = self.behaviour.pop(0) if self.behaviour else GOOD
        if isinstance(b, Exception):
            raise b
        return FakeResp(b)


class FakeClient:
    def __init__(self, *behaviour):
        self.models = FakeModels(behaviour)


def make(tmp_path, *behaviour, step_budget=10, retries=2):
    s = Settings()
    s.mode, s.gemini_model, s.max_retries = "live", "test-flash-model", retries
    client = FakeClient(*behaviour)
    llm = GeminiLLM(settings=s, quota=QuotaManager(100, 1000, step_budget=step_budget, sleeper=lambda _: None),
                    cache=ResponseCache(tmp_path / "c.db"), client=client, sleeper=lambda _: None)
    return llm, client


def client_error(code, msg, status=""):
    return errors.ClientError(code, {"error": {"code": code, "message": msg, "status": status}})


def test_missing_api_key():
    s = Settings()
    s.mode, s.gemini_model = "live", "some-model"
    with pytest.raises(MissingAPIKeyError):
        build_llm(s)


def test_invalid_model_name_config():
    s = Settings()
    s.mode, s.gemini_model = "live", ""
    with pytest.raises(ModelNotFoundError):
        GeminiLLM(settings=s, client=FakeClient())


def test_success_and_tokens(tmp_path):
    llm, client = make(tmp_path, GOOD)
    r = llm.generate("critic", "sys", "p", CriticOutput)
    assert r.parsed.passed and r.input_tokens == 11 and client.models.calls == 1


def test_invalid_api_key_no_retry(tmp_path):
    llm, client = make(tmp_path, client_error(400, "API key not valid. Please pass a valid API key.", "INVALID_ARGUMENT"))
    with pytest.raises(InvalidAPIKeyError):
        llm.generate("critic", "sys", "p", CriticOutput)
    assert client.models.calls == 1


def test_model_not_found(tmp_path):
    llm, client = make(tmp_path, client_error(404, "models/xyz is not found", "NOT_FOUND"))
    with pytest.raises(ModelNotFoundError):
        llm.generate("critic", "sys", "p", CriticOutput)


def test_quota_429_daily_blocks_further_calls(tmp_path):
    llm, client = make(tmp_path, client_error(429, "Quota exceeded for metric: GenerateRequestsPerDay", "RESOURCE_EXHAUSTED"))
    with pytest.raises(LLMRateLimitError):
        llm.generate("critic", "sys", "p", CriticOutput)
    assert client.models.calls == 1
    with pytest.raises(QuotaExceededError):
        llm.generate("critic", "sys", "p2", CriticOutput)
    assert client.models.calls == 1  # durduruldu, yeni istek yok


def test_timeout_retries_counted_then_fails(tmp_path):
    llm, client = make(tmp_path, httpx.ReadTimeout("t"), httpx.ReadTimeout("t"), httpx.ReadTimeout("t"))
    with pytest.raises(LLMTimeoutError):
        llm.generate("critic", "sys", "p", CriticOutput)
    assert client.models.calls == 3
    assert llm.quota.step_count == 3  # retry'lar bütçeye dahil


def test_timeout_then_success(tmp_path):
    llm, client = make(tmp_path, httpx.ReadTimeout("t"), GOOD)
    assert llm.generate("critic", "sys", "p", CriticOutput).attempts == 2


def test_broken_json_controlled_error(tmp_path):
    llm, client = make(tmp_path, '{"passed": tru', "not json", "{}")
    with pytest.raises(LLMOutputError):
        llm.generate("critic", "sys", "p", CriticOutput)


def test_cache_prevents_repeat_request(tmp_path):
    llm, client = make(tmp_path, GOOD)
    llm.generate("critic", "sys", "same", CriticOutput)
    r2 = llm.generate("critic", "sys", "same", CriticOutput)
    assert r2.cached and client.models.calls == 1


def test_step_budget(tmp_path):
    llm, client = make(tmp_path, step_budget=2)
    llm.generate("a", "s", "1", CriticOutput)
    llm.generate("a", "s", "2", CriticOutput)
    with pytest.raises(StepBudgetExceeded):
        llm.generate("a", "s", "3", CriticOutput)
    llm.quota.begin_step()
    llm.generate("a", "s", "3", CriticOutput)


def test_rpm_limit_waits_with_fake_clock():
    t = [0.0]
    slept = []
    q = QuotaManager(rpm_limit=2, rpd_limit=100, clock=lambda: t[0], sleeper=lambda s: (slept.append(s), t.__setitem__(0, t[0] + s)))
    q.acquire(); q.acquire(); q.acquire()
    assert slept and slept[0] > 59


def test_503_overloaded_is_retried_and_reported_clearly(tmp_path):
    err = errors.ServerError(503, {"error": {"code": 503, "message": "This model is currently experiencing high demand.", "status": "UNAVAILABLE"}})
    llm, client = make(tmp_path, err, err, err)
    with pytest.raises(LLMOverloadedError) as ei:
        llm.generate("critic", "sys", "p", CriticOutput)
    assert client.models.calls == 3 and "503" in str(ei.value)
