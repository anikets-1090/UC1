import json
from typing import Any


def dump(payload: Any) -> str:
    """Serialise a tool result for the LLM."""
    return json.dumps(payload, indent=2)


def page(items: list, total: int, offset: int, note: str = "") -> dict:
    """Wrap one page of results with the paging metadata the agent needs."""
    result = {
        "total": total,
        "offset": offset,
        "returned": len(items),
        "has_more": offset + len(items) < total,
        "items": items,
    }
    if result["has_more"]:
        result["note"] = note or "More results exist; call again with a higher offset."
    return result
