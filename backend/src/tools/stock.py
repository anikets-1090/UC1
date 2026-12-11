from langchain.tools import tool

from ..config import DEFAULT_LIMIT
from ..inventory import get_snapshot
from ._common import dump, page
from .schemas import LowStockInput, ReorderInput


@tool(args_schema=LowStockInput)
def check_low_stock(threshold: int = 100, limit: int = DEFAULT_LIMIT, offset: int = 0) -> str:
    """List medicines whose sellable (non-expired) stock, summed across all
    batches, is below the threshold. Lowest stock first, paged."""
    low = get_snapshot().below_stock(threshold)
    if not low:
        return "No medicines have low stock."
    items = [
        {
            "name": s["name"],
            "sellable_stock": s["sellable_stock"],
            "expired_stock": s["expired_stock"],
            "expiring_soon_stock": s["expiring_soon_stock"],
        }
        for s in low[offset: offset + limit]
    ]
    return dump(page(items, len(low), offset))


@tool(args_schema=ReorderInput)
def get_reorder_suggestions(
    threshold: int = 100, target_stock: int = 200, limit: int = DEFAULT_LIMIT, offset: int = 0
) -> str:
    """Suggest what to reorder (lowest stock first, paged): for each medicine
    below the threshold, the quantity needed to reach the target stock, plus the
    supplier and estimated cost based on its most recently received batch."""
    low = get_snapshot().below_stock(threshold)
    if not low:
        return "No medicines need reordering."
    items = []
    for s in low[offset: offset + limit]:
        latest = max(s["batches"], key=lambda b: b["received_date"])
        quantity = max(target_stock - s["sellable_stock"], 0)
        items.append({
            "name": s["name"],
            "sellable_stock": s["sellable_stock"],
            "expiring_soon_stock": s["expiring_soon_stock"],
            "order_quantity": quantity,
            "supplier": latest["supplier"],
            "unit_purchase_price": latest["purchase_price"],
            "estimated_cost": quantity * latest["purchase_price"],
        })
    return dump(page(items, len(low), offset))
