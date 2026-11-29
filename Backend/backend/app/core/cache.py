"""Process-local TTL cache for hot read paths under high concurrent load."""

from __future__ import annotations

import time
from threading import Lock
from typing import Any, Callable, TypeVar

T = TypeVar("T")

_lock = Lock()
_store: dict[str, tuple[float, Any]] = {}


def cache_get(key: str) -> Any | None:
    with _lock:
        item = _store.get(key)
        if item is None:
            return None
        expires_at, value = item
        if expires_at < time.monotonic():
            _store.pop(key, None)
            return None
        return value


def cache_set(key: str, value: Any, ttl_seconds: float) -> None:
    with _lock:
        _store[key] = (time.monotonic() + max(0.05, ttl_seconds), value)


def cache_delete_prefix(prefix: str) -> None:
    with _lock:
        doomed = [key for key in _store if key.startswith(prefix)]
        for key in doomed:
            _store.pop(key, None)


def cache_clear() -> None:
    with _lock:
        _store.clear()


def cached(key: str, ttl_seconds: float, factory: Callable[[], T]) -> T:
    hit = cache_get(key)
    if hit is not None:
        return hit  # type: ignore[return-value]
    value = factory()
    cache_set(key, value, ttl_seconds)
    return value
