from langchain.tools import tool

from ..inventory import get_snapshot
from ._common import dump
from .schemas import BillInput


@tool(args_schema=BillInput)
def get_medicine_bill(medicine_names: list[str], quantities: list[int]) -> str:
    """Calculate a bill in INR. Stock is taken FEFO from non-expired batches.
    A medicine that is unknown or lacks enough sellable stock is not billed and
    is reported with a note. This only quotes a bill; it does not reduce stock."""
    if len(medicine_names) != len(quantities):
        return "Error: The number of medicine names and quantities must match."

    snapshot = get_snapshot()
    # Remaining stock per batch across the whole bill (filled lazily), so
    # repeated lines for the same medicine cannot take the same units twice.
    remaining: dict[str, int] = {}

    lines, total = [], 0
    for name, qty in zip(medicine_names, quantities):
        medicine = snapshot.by_name.get(name.strip().lower())
        if medicine is None:
            lines.append({"name": name, "quantity": qty, "billed": False,
                          "note": "Medicine not found"})
            continue

        usable = [b for b in medicine["batches"] if b["status"] != "expired"]
        for b in usable:
            remaining.setdefault(b["batch_id"], b["stock"])
        available = sum(remaining[b["batch_id"]] for b in usable)
        if available < qty:
            lines.append({"name": medicine["name"], "quantity": qty, "billed": False,
                          "note": f"Insufficient sellable stock: {available} available"})
            continue

        needed, used = qty, []
        for batch in usable:
            take = min(needed, remaining[batch["batch_id"]])
            if take:
                remaining[batch["batch_id"]] -= take
                used.append({"batch_id": batch["batch_id"], "quantity": take,
                             "expiry_date": batch["expiry_date"]})
                needed -= take
            if not needed:
                break

        cost = medicine["price"] * qty
        total += cost
        lines.append({"name": medicine["name"], "quantity": qty, "billed": True,
                      "unit_price": medicine["price"], "cost": cost, "batches_used": used})

    return dump({"bill_details": lines, "total_bill": total})
