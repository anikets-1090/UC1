from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BACKEND_DIR / "data"

# Inventory source file (medicines with batches).
DATA_FILE = DATA_DIR / "inventory.json"

# Batches expiring within this many days are flagged "expiring_soon".
EXPIRY_WARNING_DAYS = 90

# List tools are paginated so the LLM never receives unbounded output.
DEFAULT_LIMIT = 20
MAX_LIMIT = 100
