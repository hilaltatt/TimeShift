"""Ücretsiz API kotasını korumak için merkezi istek yöneticisi.

- Dakikalık (RPM) ve günlük (RPD) limitler kullanıcı tarafından .env ile ayarlanır.
- Simülasyon adımı başına en fazla MAX_CALLS_PER_STEP istek (retry'lar dahil).
- Gerçek kalan kota API'den öğrenilemez; buradaki sayılar YEREL SAYAÇTIR.
- Çağrılar sıralıdır (threading.Lock); eşzamanlı kontrolsüz çağrı yapılmaz.
"""
from __future__ import annotations

import threading
import time
from collections import deque
from datetime import datetime, timezone
from typing import Callable

from config import MAX_CALLS_PER_STEP


class QuotaExceededError(RuntimeError):
    """Yerel kota veya adım bütçesi doldu (yeni çağrı yapılmaz)."""


class StepBudgetExceeded(QuotaExceededError):
    pass


class QuotaManager:
    def __init__(self, rpm_limit: int = 10, rpd_limit: int = 200, step_budget: int = MAX_CALLS_PER_STEP,
                 daily_count_loader: Callable[[], int] | None = None,
                 clock: Callable[[], float] = time.monotonic, sleeper: Callable[[float], None] = time.sleep):
        self.rpm_limit = max(1, rpm_limit)
        self.rpd_limit = max(1, rpd_limit)
        self.step_budget = step_budget
        self._clock = clock
        self._sleep = sleeper
        self._lock = threading.Lock()
        self._minute_window: deque[float] = deque()
        self._day = datetime.now(timezone.utc).date()
        self.daily_count = daily_count_loader() if daily_count_loader else 0
        self.step_count = 0
        self.total_count = 0
        self.blocked_reason: str | None = None

    # ------------------------------------------------------------ step budget
    def begin_step(self) -> None:
        self.step_count = 0

    def remaining_in_step(self) -> int:
        return self.step_budget - self.step_count

    # ------------------------------------------------------------ acquire
    def acquire(self, wait: bool = True) -> None:
        """Bir API isteği için izin al. İzin yoksa QuotaExceededError."""
        with self._lock:
            today = datetime.now(timezone.utc).date()
            if today != self._day:
                self._day, self.daily_count, self.blocked_reason = today, 0, None
            if self.blocked_reason:
                raise QuotaExceededError(self.blocked_reason)
            if self.step_count >= self.step_budget:
                raise StepBudgetExceeded(
                    f"Bu simülasyon adımı için {self.step_budget} isteklik bütçe doldu (yeniden denemeler dahil).")
            if self.daily_count >= self.rpd_limit:
                raise QuotaExceededError(
                    f"Yerel günlük istek sınırına ulaşıldı ({self.rpd_limit}). Yeni simülasyon çağrıları durduruldu.")
            now = self._clock()
            while self._minute_window and now - self._minute_window[0] >= 60:
                self._minute_window.popleft()
            if len(self._minute_window) >= self.rpm_limit:
                wait_s = 60 - (now - self._minute_window[0]) + 0.5
                if not wait or wait_s > 65:
                    raise QuotaExceededError("Dakikalık istek sınırı doldu.")
                self._sleep(wait_s)
                now = self._clock()
                while self._minute_window and now - self._minute_window[0] >= 60:
                    self._minute_window.popleft()
            self._minute_window.append(now)
            self.step_count += 1
            self.daily_count += 1
            self.total_count += 1

    def block(self, reason: str) -> None:
        """API 429 (günlük kota) döndürdüğünde yeni çağrıları durdurur."""
        self.blocked_reason = reason

    def snapshot(self) -> dict:
        return {
            "rpm_limit": self.rpm_limit,
            "rpd_limit": self.rpd_limit,
            "daily_count_local": self.daily_count,
            "step_count": self.step_count,
            "step_budget": self.step_budget,
            "blocked_reason": self.blocked_reason,
            "note": "Yerel sayaç – API'nin gerçek kalan kotası değildir.",
        }
