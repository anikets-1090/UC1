import json

from .. import config


def read_inventory() -> list[dict]:
    """Return the medicine records exactly as stored in the inventory file."""
    with open(config.DATA_FILE, "r", encoding="utf-8") as file:
        return json.load(file)["medicines"]


def inventory_version() -> int:
    """A value that changes whenever the inventory file is modified."""
    return config.DATA_FILE.stat().st_mtime_ns
