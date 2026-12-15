import json
import logging
import os

import redis
from dotenv import load_dotenv

load_dotenv()
log = logging.getLogger(__name__)

_client: redis.Redis | None = None
_checked = False


def _get_client() -> redis.Redis | None:
    global _client, _checked
    if _checked:
        return _client
    _checked = True
    url = os.getenv("REDIS_URL")
    if not url:
        log.warning("REDIS_URL not set; running without cache.")
        return None
    try:
        client = redis.Redis.from_url(url, decode_responses=True, socket_timeout=5, socket_connect_timeout=5)
        client.ping()
        _client = client
    except redis.RedisError as exc:
        log.warning("Redis unavailable (%s); running without cache.", exc)
    return _client


def cache_get(key: str):
    client = _get_client()
    if client is None:
        return None
    try:
        raw = client.get(key)
        return json.loads(raw) if raw is not None else None
    except (redis.RedisError, ValueError) as exc:
        log.warning("Redis get failed: %s", exc)
        return None


def cache_set(key: str, value, ex: int | None = None) -> None:
    client = _get_client()
    if client is None:
        return
    try:
        client.set(key, json.dumps(value, separators=(",", ":")), ex=ex)
    except redis.RedisError as exc:
        log.warning("Redis set failed: %s", exc)


def cache_delete_prefix(prefix: str, keep: str | None = None) -> None:
    """Delete all keys starting with `prefix` (except `keep`) using SCAN, never KEYS."""
    client = _get_client()
    if client is None:
        return
    try:
        stale = [k for k in client.scan_iter(match=f"{prefix}*", count=500) if k != keep]
        if stale:
            client.delete(*stale)
    except redis.RedisError as exc:
        log.warning("Redis delete failed: %s", exc)
