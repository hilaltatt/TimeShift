"""LLM istemcileri.

- GeminiLLM : Live Mode – resmi google-genai SDK, structured output (Pydantic şeması).
- MockLLM   : Test/Demo Mode – core/mock_llm.py (API çağrısı yapmaz).

Gemini katmanı:
- Yerel önbellek (aynı model+prompt için tekrar API isteği gönderilmez).
- Timeout, sınırlı retry + exponential backoff; her deneme kota bütçesine sayılır.
- 429 / 401-403 / 404 / bağlantı / bozuk JSON hataları ayrı sınıflarla raporlanır.
- Ücretli modele veya servise otomatik geçiş YOKTUR.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Type

from pydantic import BaseModel, ValidationError

from config import CACHE_DIR, Settings, get_api_key
from core.quota_manager import QuotaExceededError, QuotaManager, StepBudgetExceeded  # noqa: F401 (re-export)


# ------------------------------------------------------------------ errors
class LLMError(RuntimeError):
    user_message = "LLM çağrısı başarısız oldu."


class MissingAPIKeyError(LLMError):
    user_message = "GEMINI_API_KEY bulunamadı. .env dosyasına ücretsiz Google AI Studio anahtarınızı ekleyin."


class InvalidAPIKeyError(LLMError):
    user_message = "API anahtarı geçersiz veya bu model için yetkisiz (401/403)."


class ModelNotFoundError(LLMError):
    user_message = "Model bulunamadı veya erişilemiyor. scripts/test_api.py ile erişilebilir modelleri listeleyin."


class LLMTimeoutError(LLMError):
    user_message = "API isteği zaman aşımına uğradı."


class LLMConnectionError(LLMError):
    user_message = "API'ye bağlanılamadı."


class LLMOverloadedError(LLMConnectionError):
    user_message = ("Model şu an Google tarafında aşırı yoğun (503). Bu bizim kodumuzdan kaynaklanmıyor; "
                    "birkaç dakika sonra tekrar deneyin veya .env içinde GEMINI_MODEL ile başka bir model seçin.")


class LLMOutputError(LLMError):
    user_message = "Model geçerli JSON/şemaya uygun çıktı üretmedi."


class LLMRateLimitError(LLMError):
    user_message = "API kota sınırı (429). Bir süre sonra tekrar deneyin."


@dataclass
class LLMResult:
    parsed: BaseModel
    raw_text: str
    cached: bool = False
    attempts: int = 0
    latency_s: float = 0.0
    input_tokens: int | None = None
    output_tokens: int | None = None
    meta: dict = field(default_factory=dict)


def parse_structured(text: str, schema: Type[BaseModel]) -> BaseModel:
    """JSON metnini şemaya göre doğrular. Kod bloğu çitlerini tolere eder."""
    t = (text or "").strip()
    if t.startswith("```"):
        t = t.strip("`")
        t = t[t.find("{"):] if "{" in t else t
    try:
        return schema.model_validate_json(t)
    except (ValidationError, ValueError) as exc:
        raise LLMOutputError(f"{schema.__name__} şemasına uymayan çıktı: {str(exc)[:300]}") from exc


# ------------------------------------------------------------------ cache
class ResponseCache:
    def __init__(self, path: Path | None = None):
        self.path = Path(path or CACHE_DIR / "llm_cache.db")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.path) as con:
            con.execute("CREATE TABLE IF NOT EXISTS cache (key TEXT PRIMARY KEY, text TEXT, created REAL)")

    @staticmethod
    def make_key(*parts: str) -> str:
        return hashlib.sha256("\x1f".join(parts).encode("utf-8")).hexdigest()

    def get(self, key: str) -> str | None:
        with sqlite3.connect(self.path) as con:
            row = con.execute("SELECT text FROM cache WHERE key=?", (key,)).fetchone()
        return row[0] if row else None

    def put(self, key: str, text: str) -> None:
        with sqlite3.connect(self.path) as con:
            con.execute("INSERT OR REPLACE INTO cache VALUES (?,?,?)", (key, text, time.time()))


# ------------------------------------------------------------------ base
class BaseLLM:
    mode: str = "base"
    model_name: str = "-"
    is_real_inference: bool = False

    def generate(self, agent: str, system: str, prompt: str, schema: Type[BaseModel],
                 context: dict | None = None) -> LLMResult:  # pragma: no cover
        raise NotImplementedError


# ------------------------------------------------------------------ gemini
class GeminiLLM(BaseLLM):
    mode = "live"
    is_real_inference = True

    def __init__(self, settings: Settings | None = None, quota: QuotaManager | None = None,
                 cache: ResponseCache | None = None, client: Any = None,
                 sleeper: Callable[[float], None] = time.sleep, usage_logger: Callable[[dict], None] | None = None):
        self.settings = settings or Settings()
        self.model_name = self.settings.gemini_model
        self.quota = quota or QuotaManager(self.settings.rpm_limit, self.settings.rpd_limit)
        self.cache = cache or ResponseCache()
        self._client = client
        self._sleep = sleeper
        self.usage_logger = usage_logger
        if not self.model_name:
            raise ModelNotFoundError("GEMINI_MODEL .env içinde tanımlı değil (scripts/test_api.py modelleri listeler).")
        if self._client is None and not get_api_key():
            raise MissingAPIKeyError(MissingAPIKeyError.user_message)

    @property
    def client(self):
        if self._client is None:
            from google import genai
            from google.genai import types
            self._client = genai.Client(
                api_key=get_api_key(),
                http_options=types.HttpOptions(timeout=self.settings.timeout_s * 1000),
            )
        return self._client

    def _config(self, system: str, schema: Type[BaseModel]):
        from google.genai import types
        return types.GenerateContentConfig(
            system_instruction=system,
            response_mime_type="application/json",
            response_schema=schema,
            temperature=0.7,
        )

    def _classify(self, exc: Exception) -> tuple[type[LLMError], bool]:
        """(hata sınıfı, retry yapılabilir mi)"""
        code = getattr(exc, "code", None)
        msg = str(exc).lower()
        name = type(exc).__name__.lower()
        if code == 429 or "resource_exhausted" in msg:
            return LLMRateLimitError, ("perday" not in msg.replace(" ", "") and "per day" not in msg)
        if code in (401, 403) or "api key not valid" in msg or "permission_denied" in msg:
            return InvalidAPIKeyError, False
        if code == 404 or ("not found" in msg and "model" in msg):
            return ModelNotFoundError, False
        if code == 400:
            if "api key" in msg:
                return InvalidAPIKeyError, False
            return LLMError, False
        if "timeout" in name or "timeout" in msg or "timed out" in msg:
            return LLMTimeoutError, True
        if code == 503 or "unavailable" in msg or "high demand" in msg or "overloaded" in msg:
            return LLMOverloadedError, True
        if code is not None and 500 <= int(code) < 600:
            return LLMConnectionError, True
        if "connect" in name or "connection" in msg or isinstance(exc, (ConnectionError, OSError)):
            return LLMConnectionError, True
        return LLMError, False

    def generate(self, agent: str, system: str, prompt: str, schema: Type[BaseModel],
                 context: dict | None = None) -> LLMResult:
        key = ResponseCache.make_key(self.model_name, agent, system, prompt, schema.__name__,
                                     json.dumps(schema.model_json_schema(), sort_keys=True))
        cached = self.cache.get(key)
        if cached is not None:
            return LLMResult(parsed=parse_structured(cached, schema), raw_text=cached, cached=True)

        attempts, last_exc = 0, None
        max_attempts = 1 + max(0, self.settings.max_retries)
        start = time.perf_counter()
        while attempts < max_attempts:
            self.quota.acquire()  # retry'lar da bütçeye sayılır; doluysa QuotaExceededError
            attempts += 1
            try:
                resp = self.client.models.generate_content(
                    model=self.model_name, contents=prompt, config=self._config(system, schema))
                text = getattr(resp, "text", None) or ""
                usage = getattr(resp, "usage_metadata", None)
                tin = getattr(usage, "prompt_token_count", None) if usage else None
                tout = getattr(usage, "candidates_token_count", None) if usage else None
                self._log_usage(agent, "ok", tin, tout, attempts)
                parsed = parse_structured(text, schema)  # bozuk JSON → LLMOutputError
                self.cache.put(key, text)
                return LLMResult(parsed=parsed, raw_text=text, attempts=attempts,
                                 latency_s=time.perf_counter() - start, input_tokens=tin, output_tokens=tout)
            except LLMOutputError as exc:
                last_exc = exc
                self._log_usage(agent, f"invalid_output: {str(exc)[:160]}", None, None, attempts)
                continue  # bir sonraki denemede yeniden üretim (bütçe dahilinde)
            except QuotaExceededError:
                raise
            except Exception as exc:  # SDK / ağ hataları
                err_cls, retryable = self._classify(exc)
                self._log_usage(agent, f"{err_cls.__name__}: {type(exc).__name__} {str(exc)[:160]}", None, None, attempts)
                if err_cls is LLMRateLimitError and not retryable:
                    self.quota.block("API günlük kotası doldu (429). Yeni simülasyon çağrıları durduruldu.")
                if not retryable or attempts >= max_attempts:
                    raise err_cls(f"{err_cls.user_message} Ayrıntı: {str(exc)[:200]}") from exc
                last_exc = exc
                # 503/aşırı yük ve dakika sınırı için daha uzun bekleme (5 sn, 10 sn, …)
                self._sleep(min(5 * 2 ** (attempts - 1), 30))
        if isinstance(last_exc, LLMError):
            raise last_exc
        raise LLMError(f"Deneme sınırı aşıldı: {last_exc}")

    def _log_usage(self, agent: str, status: str, tin, tout, attempt: int) -> None:
        if self.usage_logger:
            try:
                self.usage_logger({"agent": agent, "model": self.model_name, "status": status,
                                   "input_tokens": tin, "output_tokens": tout, "attempt": attempt})
            except Exception:
                pass


def build_llm(settings: Settings | None = None, **kwargs) -> BaseLLM:
    """Çalışma moduna göre istemci üretir. Live modda anahtar/model yoksa hata fırlatır;
    otomatik olarak demo/ücretli moda GEÇMEZ – çağıran tarafa bildirir."""
    settings = settings or Settings()
    if settings.mode == "live":
        return GeminiLLM(settings=settings, **kwargs)
    from core.mock_llm import MockLLM
    return MockLLM(mode=settings.mode)
