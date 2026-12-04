import json
from pathlib import Path
from datetime import date

from langchain.tools import tool

DATA_FILE = Path(__file__).resolve().parents[1] / "data" / "inventory.json"


def read_inventory():
    with open(DATA_FILE, "r", encoding="utf-8") as file:
        data = json.load(file)

    return data["medicines"]


# Tool 1: Medicine details
@tool
def get_medicine_details(medicine_name: str) -> str:
    """Return inventory details for a medicine by name."""
    medicines = read_inventory()

    for medicine in medicines:
        if medicine["name"].lower() == medicine_name.lower():
            return json.dumps(medicine, indent=2)

    return f"Medicine {medicine_name} not found."


# Tool 2: Low Stock Check
@tool
def check_low_stock(threshold: int = 100) -> str:
    """List medicines with stock below the specified threshold."""
    medicines = read_inventory()

    low_stock = [
        medicine for medicine in medicines
        if medicine["stock"] < threshold
    ]

    if not low_stock:
        return "No medicines have low stock."

    return json.dumps(low_stock, indent=2)


# Tool 3: Check expiring medicines
@tool
def get_expiring_medicines() -> str:
    """List medicines that are expired or expire within 90 days."""
    medicines = read_inventory()
    today = date.today()

    expiring = []

    for medicine in medicines:
        expiry = date.fromisoformat(medicine["expiry_date"])
        days_left = (expiry - today).days

        if days_left <= 90:
            expiring.append({
                "name": medicine["name"],
                "expiry_date": medicine["expiry_date"],
                "days_left": days_left
            })

    if not expiring:
        return "No expired or soon-to-expire medicines found."

    return json.dumps(expiring, indent=2)


# Tool 4: Calculate medicine bill
@tool
def get_medicine_bill(medicine_names: list, quantities: list) -> str:
    """Calculate the total bill for a list of medicines and their quantities."""

    if len(medicine_names) != len(quantities):
        return "Error: The number of medicine names and quantities must match."

    medicines = read_inventory()
    total_bill = 0
    bill_details = []

    for name, qty in zip(medicine_names, quantities):
        medicine = next((m for m in medicines if m["name"].lower() == name.lower()), None)
        if medicine:
            cost = medicine.get("price", 0) * qty
            total_bill += cost
            bill_details.append({
                "name": medicine["name"],
                "quantity": qty,
                "unit_price": medicine.get("price", 0),
                "cost": cost
            })
        else:
            bill_details.append({
                "name": name,
                "quantity": qty,
                "unit_price": 0,
                "cost": 0,
                "note": "Medicine not found"
            })

    return json.dumps({
        "bill_details": bill_details,
        "total_bill": total_bill
    }, indent=2)
