"""Helpers shared by the step modules (kept out of tests/steps so steps are registered only once)."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from spendwise import validate as V  # noqa: E402


def new_data():
    return {"month": "2026-11", "transactions": [], "recurring": [], "budgets": {}, "goals": []}


def data(ctx):
    if not hasattr(ctx, "data"):
        ctx.data = new_data()
    return ctx.data


def cats(ctx):
    return getattr(ctx, "categories", None) or V.default_categories()


def add_tx(ctx, date, description, category, amount, typ, note=""):
    d = data(ctx)
    d["transactions"].append({"id": f"x{len(d['transactions']) + 1}", "date": date, "description": description,
                              "category": category, "amount": amount, "type": typ, "note": note})


def dash(value):
    return "—" if value is None else str(value)


def same(actual, expected, label):
    assert actual == expected, f"{label}:\n  actual   {actual}\n  expected {expected}"
