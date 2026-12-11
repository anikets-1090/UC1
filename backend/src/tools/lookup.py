from langchain.tools import tool

from ..config import DEFAULT_LIMIT
from ..inventory import get_snapshot
from ._common import dump, page
from .schemas import (
    BatchInput,
    CategoryInput,
    MedicineNameInput,
    PageInput,
    SupplierInput,
)


@tool(args_schema=MedicineNameInput)
def get_medicine_details(medicine_name: str) -> str:
    """Get one medicine's price, total/sellable/expired stock and every batch
    (old and new) with supplier, purchase price, expiry date and status."""
    medicine = get_snapshot().by_name.get(medicine_name.strip().lower())
    if medicine is None:
        return f"Medicine {medicine_name} not found."
    return dump(medicine)


@tool(args_schema=PageInput)
def list_medicines(limit: int = DEFAULT_LIMIT, offset: int = 0) -> str:
    """List medicines (paged) with category, selling price, batch count and
    total, sellable and expired stock. Use for overview questions."""
    summaries = get_snapshot().summaries
    items = [
        {
            "name": s["name"],
            "category": s["category"],
            "price": s["price"],
            "batches": len(s["batches"]),
            "total_stock": s["total_stock"],
            "sellable_stock": s["sellable_stock"],
            "expired_stock": s["expired_stock"],
        }
        for s in summaries[offset: offset + limit]
    ]
    return dump(page(items, len(summaries), offset))


@tool(args_schema=CategoryInput)
def get_medicines_by_category(category: str, limit: int = DEFAULT_LIMIT, offset: int = 0) -> str:
    """List medicines in a category (for example Antibiotic), paged, with stock."""
    matches = get_snapshot().by_category.get(category.strip().lower())
    if not matches:
        return f"No medicines found in category {category}."
    items = [
        {
            "name": s["name"],
            "price": s["price"],
            "sellable_stock": s["sellable_stock"],
            "expired_stock": s["expired_stock"],
        }
        for s in matches[offset: offset + limit]
    ]
    return dump(page(items, len(matches), offset))


@tool(args_schema=BatchInput)
def get_batch_details(batch_id: str) -> str:
    """Look up a single batch by its batch id and return its medicine, supplier,
    dates, stock, purchase price and expiry status."""
    found = get_snapshot().by_batch.get(batch_id.strip().lower())
    if found is None:
        return f"Batch {batch_id} not found."
    summary, batch = found
    return dump({"medicine": summary["name"], **batch})


@tool(args_schema=SupplierInput)
def get_supplier_stock(supplier: str, limit: int = DEFAULT_LIMIT, offset: int = 0) -> str:
    """List batches supplied by a supplier (paged) with stock, purchase price and
    expiry status, plus the supplier's total stock across all its batches."""
    entry = get_snapshot().by_supplier.get(supplier.strip().lower())
    if entry is None:
        return f"No batches found for supplier {supplier}."
    rows = entry["rows"]
    result = page(rows[offset: offset + limit], len(rows), offset)
    result["total_stock"] = entry["total_stock"]
    return dump(result)
