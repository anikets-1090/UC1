"""LangChain tools for the PharmaAssist inventory agent.

Layout:
    schemas.py   input schemas (Pydantic)
    lookup.py    medicine / batch / category / supplier lookups
    stock.py     low stock and reorder suggestions
    expiry.py    expiry reports
    finance.py   inventory valuation
    billing.py   FEFO bill quotes
Business rules and the cached index live in `src.inventory`.
"""
from ..inventory import warm_up
from .billing import get_medicine_bill
from .expiry import get_expiring_medicines
from .finance import get_inventory_valuation
from .lookup import (
    get_batch_details,
    get_medicine_details,
    get_medicines_by_category,
    get_supplier_stock,
    list_medicines,
)
from .stock import check_low_stock, get_reorder_suggestions

INVENTORY_TOOLS = [
    get_medicine_details,
    list_medicines,
    get_medicines_by_category,
    get_batch_details,
    check_low_stock,
    get_expiring_medicines,
    get_supplier_stock,
    get_inventory_valuation,
    get_reorder_suggestions,
    get_medicine_bill,
]

__all__ = ["INVENTORY_TOOLS", "warm_up"]
