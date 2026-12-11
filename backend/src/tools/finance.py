from langchain.tools import tool

from ..inventory import get_snapshot
from ._common import dump
from .schemas import ValuationInput


@tool(args_schema=ValuationInput)
def get_inventory_valuation(limit: int = 10) -> str:
    """Report the money value of stock in INR: totals for cost value (purchase
    price), retail value (selling price) of sellable stock, potential profit and
    purchase cost lost in expired stock, plus the medicines with the largest
    expired loss."""
    valuation = get_snapshot().valuation
    return dump({"totals": valuation["totals"],
                 "top_expired_loss": valuation["rows"][:limit]})
