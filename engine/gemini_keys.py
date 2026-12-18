"""
Thread-safe Multi-Key Failover Pool (engine/gemini_keys.py) for AstroLab Studio.
- Loads comma-separated GEMINI_API_KEYS from .env (falls back to single GEMINI_API_KEY)
- Tracks active key index (Key #1, Key #2, ...), per-key RPM cooldowns, and daily exhaustion
- Automatically switches to the next available key on 429 / RESOURCE_EXHAUSTED / quota errors
- SECURITY: NEVER prints, logs, or exposes any API key string or prefix
"""
import os
import re
import threading
import time
from pathlib import Path
from typing import Callable, TypeVar

from dotenv import load_dotenv

T = TypeVar("T")

_POOL_LOCK = threading.Lock()
_POOL_INSTANCE: "GeminiKeyPool | None" = None


class GeminiKeyPool:
    def __init__(self, keys: list[str]) -> None:
        self._keys = [k.strip() for k in keys if k and k.strip()]
        self._lock = threading.Lock()
        self._active_idx = 0
        self._cooldown_until: dict[int, float] = {}
        self._daily_exhausted: set[int] = set()
        self._invalid_keys: set[int] = set()

    @property
    def count(self) -> int:
        return len(self._keys)

    def has_keys(self) -> bool:
        return len(self._keys) > 0

    def get_key(self, exclude_indices: set[int] | None = None) -> tuple[int, str]:
        """Return (1-based key_num, api_key) for the next available key."""
        excluded = exclude_indices or set()
        slept = False
        while True:
            wait_sec = 0.0
            wait_key_num = 0
            with self._lock:
                if not self._keys:
                    raise RuntimeError(
                        "No Gemini API keys configured! Add GEMINI_API_KEYS=key1,key2 (or GEMINI_API_KEY=key1) to .env."
                    )
                now = time.monotonic()
                n = len(self._keys)
                unavailable = self._daily_exhausted | self._invalid_keys

                # 1. Try starting from active_idx for an immediately ready key
                for offset in range(n):
                    idx = (self._active_idx + offset) % n
                    if idx in unavailable or idx in excluded:
                        continue
                    if now >= self._cooldown_until.get(idx, 0.0):
                        self._active_idx = idx
                        return idx + 1, self._keys[idx]

                # 2. If all remaining untried keys are on short RPM cooldown, pick the soonest one
                non_exhausted = [
                    i for i in range(n) if i not in unavailable and i not in excluded
                ]
                if not non_exhausted:
                    raise RuntimeError(
                        f"All {n} configured Gemini API key(s) have been tried or reached their quota for this request."
                    )
                soonest = min(non_exhausted, key=lambda i: self._cooldown_until.get(i, 0.0))
                wait_sec = max(0.0, self._cooldown_until.get(soonest, 0.0) - now)
                wait_key_num = soonest + 1
                if wait_sec <= 0 or excluded or slept:
                    self._active_idx = soonest
                    return soonest + 1, self._keys[soonest]
            # Sleep OUTSIDE the lock so other threads can use/report keys meanwhile,
            # then re-check availability once.
            print(f"[Key Pool] All active keys cooling down; waiting {wait_sec:.1f}s for Key #{wait_key_num}...")
            time.sleep(min(wait_sec, 5.0))
            slept = True

    def report_quota_error(self, key_num: int, error_text: str) -> None:
        """Mark a key as cooling down (RPM) or exhausted for the session (daily) and switch to next key."""
        idx = key_num - 1
        err_lower = error_text.lower()
        # Only an explicit PerDay quota id (e.g. GenerateRequestsPerDayPerProject...)
        # means the daily quota is gone; other quota errors are per-minute cooldowns.
        is_daily = "perday" in re.sub(r"[\s_\-]", "", err_lower)
        with self._lock:
            if is_daily:
                self._daily_exhausted.add(idx)
                reason = "daily quota exhausted"
            else:
                self._cooldown_until[idx] = time.monotonic() + 30.0
                reason = "rate limit (429)"

            n = len(self._keys)
            next_idx = None
            for offset in range(1, n + 1):
                cand = (idx + offset) % n
                if cand not in self._daily_exhausted and cand not in self._invalid_keys:
                    next_idx = cand
                    break

            if next_idx is not None and next_idx != idx:
                self._active_idx = next_idx
                print(f"[Key #{key_num} {reason} -> switching to Key #{next_idx + 1}]")
            else:
                print(f"[Key #{key_num} {reason} (no other fresh keys available)]")

    def report_invalid_key(self, key_num: int, error_text: str) -> None:
        """Mark a key invalid for the rest of the session (HTTP 400/403) and switch to next."""
        idx = key_num - 1
        with self._lock:
            self._invalid_keys.add(idx)
            n = len(self._keys)
            next_idx = None
            for offset in range(1, n + 1):
                cand = (idx + offset) % n
                if cand not in self._daily_exhausted and cand not in self._invalid_keys:
                    next_idx = cand
                    break
            if next_idx is not None and next_idx != idx:
                self._active_idx = next_idx
                print(f"[Key #{key_num} rejected (400/403) -> switching to Key #{next_idx + 1}]")
            else:
                print(f"[Key #{key_num} rejected (400/403) (no other fresh keys available)]")

    def execute_with_failover(self, fn: Callable[[str], T]) -> T:
        """Execute fn(api_key), trying each configured key at most once per request."""
        if not self._keys:
            raise RuntimeError(
                "No Gemini API keys configured! Add GEMINI_API_KEYS=key1,key2 (or GEMINI_API_KEY=key1) to .env."
            )

        tried_indices: set[int] = set()
        last_err: Exception | None = None

        for _ in range(len(self._keys)):
            key_num, api_key = self.get_key(exclude_indices=tried_indices)
            tried_indices.add(key_num - 1)
            try:
                return fn(api_key)
            except Exception as exc:
                last_err = exc
                err_str = str(exc)
                err_lower = err_str.lower()
                is_quota = any(k in err_lower for k in ("429", "resource_exhausted", "quota", "rate limit"))
                if is_quota:
                    self.report_quota_error(key_num, err_str)
                    continue
                if re.search(r"\b(400|403)\b", err_str):
                    self.report_invalid_key(key_num, err_str)
                    continue
                raise exc

        raise last_err or RuntimeError("All configured Gemini API keys failed.")


def get_key_pool(base_dir: Path | None = None, reload: bool = False) -> GeminiKeyPool:
    """Load GEMINI_API_KEYS (comma-separated) or GEMINI_API_KEY from .env into a singleton pool."""
    global _POOL_INSTANCE
    with _POOL_LOCK:
        if _POOL_INSTANCE is not None and not reload:
            return _POOL_INSTANCE

        base = base_dir or Path(__file__).resolve().parent.parent
        load_dotenv(base / ".env", override=True)

        multi = os.environ.get("GEMINI_API_KEYS", "").strip()
        single = os.environ.get("GEMINI_API_KEY", "").strip()

        keys: list[str] = []
        if multi:
            keys = [k.strip() for k in multi.split(",") if k.strip()]
        elif single:
            keys = [single]

        _POOL_INSTANCE = GeminiKeyPool(keys)
        return _POOL_INSTANCE
