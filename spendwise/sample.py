"""The sample dataset of section 8 of the requirements (AC-8.2, AC-9.3)."""
from .validate import default_categories

NOVEMBER = [
    ("2026-11-01", "Salary", "Salary", "income", "5000.00"),
    ("2026-11-01", "Rent", "Housing", "expense", "1500.00"),
    ("2026-11-03", "Supermarket", "Food", "expense", "120.40"),
    ("2026-11-08", "Bakery and market", "Food", "expense", "85.10"),
    ("2026-11-12", "Fuel", "Transport", "expense", "60.00"),
    ("2026-11-14", "Pizza night", "Food", "expense", "48.00"),
    ("2026-11-17", "Supermarket", "Food", "expense", "64.50"),
    ("2026-11-20", "Electricity", "Utilities", "expense", "95.25"),
    ("2026-11-22", "Taxi to airport", "Transport", "expense", "105.00"),
    ("2026-11-27", "Restaurant", "Food", "expense", "72.30"),
]
EARLIER_SUPERMARKET = {"2026-06": "300.00", "2026-07": "320.00", "2026-08": "280.00",
                       "2026-09": "310.00", "2026-10": "350.00"}


def sample_dataset() -> dict:
    rows = []
    for month, groceries in EARLIER_SUPERMARKET.items():
        rows += [(f"{month}-01", "Salary", "Salary", "income", "5000.00"),
                 (f"{month}-01", "Rent", "Housing", "expense", "1500.00"),
                 (f"{month}-10", "Supermarket", "Food", "expense", groceries)]
    rows += NOVEMBER
    transactions = [{"id": f"t{i + 1}", "date": d, "description": desc, "category": cat, "amount": amount,
                     "type": typ, "note": ""} for i, (d, desc, cat, typ, amount) in enumerate(rows)]
    return {
        "month": "2026-11",
        "categories": default_categories(),
        "transactions": transactions,
        "recurring": [
            {"id": "r1", "description": "Streaming subscription", "category": "Entertainment", "amount": "15.99",
             "type": "expense", "day": 5, "start": "2026-06", "end": None},
            {"id": "r2", "description": "Gym membership", "category": "Health", "amount": "40.00",
             "type": "expense", "day": 31, "start": "2026-06", "end": None},
        ],
        "budgets": {"2026-11": {"Housing": "1500.00", "Food": "400.00", "Transport": "150.00",
                                "Utilities": "120.00", "Entertainment": "50.00", "Health": "60.00"}},
        "goals": [
            {"id": "g1", "name": "Emergency fund", "target": "10000.00", "saved": "6500.00", "monthly": "500.00"},
            {"id": "g2", "name": "New laptop", "target": "1800.00", "saved": "1800.00", "monthly": "0.00"},
        ],
    }
