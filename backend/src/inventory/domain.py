from datetime import date

from ..config import EXPIRY_WARNING_DAYS


def batch_status(days_left: int, warning_days: int = EXPIRY_WARNING_DAYS) -> str:
    if days_left < 0:
        return "expired"
    if days_left <= warning_days:
        return "expiring_soon"
    return "ok"


def summarize_medicine(medicine: dict, today: date | None = None) -> dict:
    """Return the medicine with per-batch expiry status and stock totals."""
    today = today or date.today()
    batches = []
    for batch in sorted(medicine["batches"], key=lambda b: b["expiry_date"]):
        days_left = (date.fromisoformat(batch["expiry_date"]) - today).days
        batches.append({**batch, "days_left": days_left, "status": batch_status(days_left)})

    return {
        "medicine_id": medicine["medicine_id"],
        "name": medicine["name"],
        "category": medicine["category"],
        "price": medicine["price"],
        "total_stock": sum(b["stock"] for b in batches),
        "sellable_stock": sum(b["stock"] for b in batches if b["status"] != "expired"),
        "expiring_soon_stock": sum(b["stock"] for b in batches if b["status"] == "expiring_soon"),
        "expired_stock": sum(b["stock"] for b in batches if b["status"] == "expired"),
        "batches": batches,
    }
