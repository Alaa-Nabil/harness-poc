"""Shared test helpers: the worked example (typed in from the requirements, section 7) and a seeded generator."""
import random

WORKED = {
    "group": ["Ana", "Bo", "Cy", "Dee"],
    "expenses": [
        {"description": "Cabin", "amount": "400.00", "payer": "Ana",
         "split": {"type": "equal", "participants": ["Ana", "Bo", "Cy", "Dee"]}},
        {"description": "Groceries", "amount": "90.00", "payer": "Bo",
         "split": {"type": "equal", "participants": ["Ana", "Bo", "Cy"]}},
        {"description": "Fuel", "amount": "60.00", "payer": "Cy",
         "split": {"type": "weights", "weights": {"Ana": 1, "Bo": 1, "Cy": 1, "Dee": 3}}},
        {"description": "Dinner", "amount": "120.00", "payer": "Dee",
         "split": {"type": "exact", "shares": {"Ana": "20.00", "Bo": "30.00", "Cy": "30.00", "Dee": "40.00"}}},
        {"description": "Museum", "amount": "10.00", "payer": "Ana",
         "split": {"type": "equal", "participants": ["Bo", "Cy", "Dee"]}},
    ],
}


def big_request(people=20, count=200, seed=7):
    rnd = random.Random(seed)
    group = [f"Person{i:02d}" for i in range(people)]
    exps = []
    for k in range(count):
        parts = rnd.sample(group, rnd.randint(1, people))
        cents = rnd.randint(1, 500000)
        amount = f"{cents // 100}.{cents % 100:02d}"
        kind = k % 3
        if kind == 0:
            split = {"type": "equal", "participants": parts}
        elif kind == 1:
            split = {"type": "weights", "weights": {p: rnd.randint(1, 100) for p in parts}}
        else:
            base = cents // len(parts)
            shares = {p: base for p in parts}
            shares[parts[0]] += cents - base * len(parts)
            split = {"type": "exact", "shares": {p: f"{v // 100}.{v % 100:02d}" for p, v in shares.items()}}
        exps.append({"description": f"Expense {k}", "amount": amount, "payer": rnd.choice(group), "split": split})
    return {"group": group, "expenses": exps}


def parse_pairs(spec):
    """'Ana 20.00, Bo 30.00' -> [('Ana', '20.00'), ('Bo', '30.00')]"""
    out = []
    for part in spec.split(","):
        part = part.strip()
        if part:
            name, _, value = part.rpartition(" ")
            out.append((name, value))
    return out
