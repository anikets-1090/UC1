"""A small Redis-like store that runs inside the app process.

It mimics the parts of the Redis API this project needs (get/set with TTL,
delete, exists, expire, ttl, keys, incr, flushall) so the code can later be
pointed at a real Redis with minimal changes. Like Redis RDB snapshots, data is
persisted to a file (write-through, atomic replace) and reloaded on start, so a
restart does not lose the cache. Values must be JSON-serialisable.

Limits: single process only (no cross-process locking) and the whole dataset
lives in memory, like Redis.
"""
import fnmatch
import json
import os
import threading
import time
from pathlib import Path
from typing import Any

DEFAULT_DUMP_FILE = Path(__file__).resolve().parent / "dump.json"


class LocalRedis:
    def __init__(self, path: Path | str | None = DEFAULT_DUMP_FILE):
        self._path = Path(path) if path else None
        self._data: dict[str, Any] = {}
        self._expires: dict[str, float] = {}  # key -> unix time
        self._lock = threading.RLock()
        self._load()

    # -- persistence -------------------------------------------------------
    def _load(self) -> None:
        if not self._path or not self._path.exists():
            return
        try:
            dump = json.loads(self._path.read_text(encoding="utf-8"))
            self._data = dump["data"]
            self._expires = {k: float(v) for k, v in dump["expires"].items()}
        except (OSError, ValueError, KeyError):
            # A corrupt dump is just a cold cache.
            self._data, self._expires = {}, {}
        self._purge_expired()

    def _save(self) -> None:
        if not self._path:
            return
        self._path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self._path.with_suffix(".tmp")
        tmp.write_text(
            json.dumps({"data": self._data, "expires": self._expires}), encoding="utf-8"
        )
        os.replace(tmp, self._path)  # atomic: readers never see a half-written file

    # -- expiry ------------------------------------------------------------
    def _is_expired(self, key: str) -> bool:
        deadline = self._expires.get(key)
        return deadline is not None and deadline <= time.time()

    def _purge_expired(self) -> None:
        for key in [k for k in self._data if self._is_expired(k)]:
            self._data.pop(key, None)
            self._expires.pop(key, None)

    # -- commands ----------------------------------------------------------
    def get(self, key: str, default: Any = None) -> Any:
        with self._lock:
            if key not in self._data:
                return default
            if self._is_expired(key):
                self._data.pop(key)
                self._expires.pop(key, None)
                return default
            return self._data[key]

    def set(self, key: str, value: Any, ex: float | None = None) -> bool:
        """Store a value; `ex` is the time-to-live in seconds."""
        with self._lock:
            self._data[key] = value
            if ex is not None:
                self._expires[key] = time.time() + ex
            else:
                self._expires.pop(key, None)
            self._save()
        return True

    def delete(self, *keys: str) -> int:
        with self._lock:
            removed = 0
            for key in keys:
                if self._data.pop(key, None) is not None:
                    removed += 1
                self._expires.pop(key, None)
            if removed:
                self._save()
            return removed

    def exists(self, key: str) -> bool:
        return self.get(key, default=_MISSING) is not _MISSING

    def expire(self, key: str, seconds: float) -> bool:
        with self._lock:
            if not self.exists(key):
                return False
            self._expires[key] = time.time() + seconds
            self._save()
            return True

    def ttl(self, key: str) -> int:
        """Seconds left; -1 if the key has no expiry, -2 if it does not exist."""
        with self._lock:
            if not self.exists(key):
                return -2
            deadline = self._expires.get(key)
            return -1 if deadline is None else max(int(deadline - time.time()), 0)

    def keys(self, pattern: str = "*") -> list[str]:
        with self._lock:
            self._purge_expired()
            return [k for k in self._data if fnmatch.fnmatchcase(k, pattern)]

    def incr(self, key: str, amount: int = 1) -> int:
        with self._lock:
            value = int(self.get(key, 0)) + amount
            self.set(key, value, ex=self._remaining(key))
            return value

    def flushall(self) -> bool:
        with self._lock:
            self._data.clear()
            self._expires.clear()
            self._save()
        return True

    def _remaining(self, key: str) -> float | None:
        deadline = self._expires.get(key)
        return None if deadline is None else max(deadline - time.time(), 0)


_MISSING = object()

_store: LocalRedis | None = None
_store_lock = threading.Lock()


def get_store() -> LocalRedis:
    """Process-wide store instance (like a shared Redis connection)."""
    global _store
    with _store_lock:
        if _store is None:
            _store = LocalRedis()
        return _store
