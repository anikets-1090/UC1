"""Local, file-backed key-value store with a Redis-like API (no server needed)."""
from .store import LocalRedis, get_store

__all__ = ["LocalRedis", "get_store"]
