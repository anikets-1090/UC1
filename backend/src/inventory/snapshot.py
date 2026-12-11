import threading
from bisect import bisect_left, bisect_right
from datetime import date, datetime, timedelta

from ..redis import get_store
from .domain import summarize_medicine
from .repository import inventory_version, read_inventory

CACHE_PREFIX = "inventory:snapshot:"


class Snapshot:
    """Indexed view of the inventory for one (file version, day)."""

    def __init__(self, summaries: list[dict]):
        self.summaries = summaries

        self.by_name: dict[str, dict] = {}
        self.by_category: dict[str, list[dict]] = {}
        self.by_batch: dict[str, tuple[dict, dict]] = {}
        self.by_supplier: dict[str, dict] = {}
        expiry_rows = []

        for s in summaries:
            self.by_name.setdefault(s["name"].lower(), s)
            self.by_category.setdefault(s["category"].lower(), []).append(s)
            for b in s["batches"]:
                self.by_batch.setdefault(b["batch_id"].lower(), (s, b))
                entry = self.by_supplier.setdefault(
                    b["supplier"].lower(), {"rows": [], "total_stock": 0}
                )
                entry["rows"].append({"medicine": s["name"], **b})
                entry["total_stock"] += b["stock"]
                expiry_rows.append(
                    (b["days_left"], s["name"], b["batch_id"], b["stock"], b["expiry_date"])
                )

        # Sorted indexes: threshold / window queries become a bisect + slice.
        self.by_sellable = sorted(summaries, key=lambda s: s["sellable_stock"])
        self._sellable_keys = [s["sellable_stock"] for s in self.by_sellable]
        self.expiry_index = sorted(expiry_rows)
        self._expiry_keys = [r[0] for r in self.expiry_index]

        self.valuation = self._build_valuation()

    def below_stock(self, threshold: int) -> list[dict]:
        """Medicines with sellable stock < threshold, lowest first."""
        return self.by_sellable[: bisect_left(self._sellable_keys, threshold)]

    def expiring_within(self, days: int) -> list[tuple]:
        """Batches with days_left <= days (expired included), soonest first."""
        return self.expiry_index[: bisect_right(self._expiry_keys, days)]

    def _build_valuation(self) -> dict:
        rows = []
        for s in self.summaries:
            cost = retail = expired_loss = 0
            for b in s["batches"]:
                if b["status"] == "expired":
                    expired_loss += b["stock"] * b["purchase_price"]
                else:
                    cost += b["stock"] * b["purchase_price"]
                    retail += b["stock"] * s["price"]
            rows.append({"name": s["name"], "cost_value": cost, "retail_value": retail,
                         "potential_profit": retail - cost, "expired_loss": expired_loss})
        totals = {k: sum(r[k] for r in rows) for k in
                  ("cost_value", "retail_value", "potential_profit", "expired_loss")}
        rows.sort(key=lambda r: r["expired_loss"], reverse=True)
        return {"rows": rows, "totals": totals}


_snapshot: Snapshot | None = None
_snapshot_key: str | None = None
_lock = threading.Lock()


def _seconds_until_midnight() -> int:
    now = datetime.now()
    midnight = datetime.combine(now.date() + timedelta(days=1), datetime.min.time())
    return max(int((midnight - now).total_seconds()), 1)


def get_snapshot() -> Snapshot:
    """Return the indexed inventory, using the local Redis-like store as a cache."""
    global _snapshot, _snapshot_key
    key = f"{CACHE_PREFIX}{inventory_version()}:{date.today()}"
    if _snapshot is not None and key == _snapshot_key:
        return _snapshot

    with _lock:
        if _snapshot is not None and key == _snapshot_key:
            return _snapshot

        store = get_store()
        summaries = store.get(key)
        if summaries is None:
            today = date.today()
            summaries = [summarize_medicine(m, today) for m in read_inventory()]
            store.delete(*store.keys(f"{CACHE_PREFIX}*"))  # drop stale versions
            store.set(key, summaries, ex=_seconds_until_midnight())

        _snapshot, _snapshot_key = Snapshot(summaries), key
        return _snapshot


def warm_up() -> None:
    """Build the index now so the first user request is not slow."""
    get_snapshot()


def reset_snapshot() -> None:
    """Drop the in-process snapshot (the store cache is untouched). For tests."""
    global _snapshot, _snapshot_key
    with _lock:
        _snapshot, _snapshot_key = None, None
