from langchain.tools import tool

from ..config import DEFAULT_LIMIT, EXPIRY_WARNING_DAYS
from ..inventory import get_snapshot
from ._common import dump, page
from .schemas import ExpiringInput


@tool(args_schema=ExpiringInput)
def get_expiring_medicines(
    days: int = EXPIRY_WARNING_DAYS, limit: int = DEFAULT_LIMIT, offset: int = 0
) -> str:
    """List batches that are already expired or expire within the given number
    of days (default 90), soonest first and paged, with medicine, batch id,
    quantity and days left."""
    rows = get_snapshot().expiring_within(days)
    if not rows:
        return "No expired or soon-to-expire medicines found."
    items = [
        {
            "name": name,
            "batch_id": batch_id,
            "stock": stock,
            "expiry_date": expiry,
            "days_left": days_left,
            "status": "expired" if days_left < 0 else "expiring_soon",
        }
        for days_left, name, batch_id, stock, expiry in rows[offset: offset + limit]
    ]
    return dump(page(items, len(rows), offset))
