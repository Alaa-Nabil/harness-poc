"""Unit tests for the tricky logic: python -m unittest discover tests"""
import ast
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from spendwise.csvio import export_csv, preview_import  # noqa: E402
from spendwise.errors import ValidationError  # noqa: E402
from spendwise.money import fmt_cents, parse_cents, pct, round_div  # noqa: E402
from spendwise.months import add_months, last_day, month_range, parse_date, valid_month  # noqa: E402
from spendwise.recurring import edit_rule  # noqa: E402
from spendwise.report import budget_line, build_report, change, goal_view  # noqa: E402
from spendwise.sample import sample_dataset  # noqa: E402


class MoneyTests(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(parse_cents("12.5"), 1250)
        self.assertEqual(parse_cents("0.01"), 1)
        self.assertEqual(parse_cents("-12.00"), -1200)
        self.assertEqual(parse_cents(12.5), 1250)
        self.assertEqual(parse_cents(7), 700)
        self.assertEqual(parse_cents("1.500"), 150)       # trailing zeros beyond 2 decimals are harmless

    def test_parse_rejects(self):
        for bad in ("", "abc", "1,5", "5.", ".5", "1e3", None, True):
            with self.assertRaises(ValueError, msg=repr(bad)):
                parse_cents(bad)
        with self.assertRaises(ValueError):
            parse_cents("1.005")
        with self.assertRaises(ValueError):
            parse_cents(0.1 + 0.2)                         # floats with noise are not money

    def test_format(self):
        self.assertEqual(fmt_cents(150000), "1500.00")
        self.assertEqual(fmt_cents(-1500), "-15.00")
        self.assertEqual(fmt_cents(5), "0.05")
        self.assertEqual(fmt_cents(0), "0.00")

    def test_round_div_half_away_from_zero(self):
        self.assertEqual(round_div(5, 2), 3)
        self.assertEqual(round_div(-5, 2), -3)
        self.assertEqual(round_div(4, 3), 1)
        self.assertEqual(round_div(-4, 3), -1)
        self.assertEqual(round_div(5, -2), -3)

    def test_pct(self):
        self.assertEqual(pct(39030, 40000, 1), "97.6")
        self.assertEqual(pct(100, 800, 1), "12.5")
        self.assertEqual(pct(1, 16, 1), "6.3")             # 6.25 -> half up
        self.assertEqual(pct(-971, 10000, 1), "-9.7")
        self.assertEqual(pct(-1, 2000, 1), "-0.1")          # -0.05 -> away from zero
        self.assertEqual(pct(0, 5, 1), "0.0")
        self.assertEqual(pct(279346, 500000, 2), "55.87")


class MonthTests(unittest.TestCase):
    def test_add_months(self):
        self.assertEqual(add_months("2026-11", 7), "2027-06")
        self.assertEqual(add_months("2026-01", -1), "2025-12")
        self.assertEqual(add_months("2026-12", 1), "2027-01")
        self.assertEqual(month_range("2027-02", 6)[0], "2026-09")

    def test_last_day(self):
        self.assertEqual([last_day(m) for m in ("2026-02", "2028-02", "1900-02", "2000-02", "2026-04", "2026-12")],
                         [28, 29, 28, 29, 30, 31])

    def test_dates(self):
        self.assertEqual(parse_date("2028-02-29"), "2028-02-29")
        for bad in ("2026-02-29", "2026-00-10", "2026-1-1", "", None, 20261101):
            with self.assertRaises(ValueError):
                parse_date(bad)
        self.assertTrue(valid_month("2026-12"))
        self.assertFalse(valid_month("2026-13"))
        self.assertFalse(valid_month("0000-01"))


class RuleTests(unittest.TestCase):
    def rules(self):
        return [{"id": "r1", "description": "Gym", "category": "Health", "amount": "40.00", "type": "expense",
                 "day": 31, "start": "2026-06", "end": None}]

    def test_split(self):
        out = edit_rule(self.rules(), "r1", {"amount": "45.00"}, "2026-11")
        self.assertEqual(len(out), 2)
        self.assertEqual(out[0]["end"], "2026-10")
        self.assertEqual((out[1]["start"], out[1]["amount"], out[1]["end"]), ("2026-11", "45.00", None))
        self.assertNotEqual(out[0]["id"], out[1]["id"])

    def test_original_is_not_modified(self):
        rules = self.rules()
        edit_rule(rules, "r1", {"amount": "45.00"}, "2026-11")
        self.assertEqual(rules, self.rules())

    def test_invalid_change(self):
        with self.assertRaises(ValidationError) as cm:
            edit_rule(self.rules(), "r1", {"day": 40}, "2026-11")
        self.assertEqual(cm.exception.errors[0]["path"], "changes.day")

    def test_unknown_rule(self):
        with self.assertRaises(ValidationError):
            edit_rule(self.rules(), "nope", {}, "2026-11")


class ReportTests(unittest.TestCase):
    def test_budget_line_borders(self):
        self.assertEqual(budget_line("F", 100000, 79900)["status"], "under")
        self.assertEqual(budget_line("F", 100000, 80000)["status"], "near")
        self.assertEqual(budget_line("F", 100000, 100000)["status"], "near")
        self.assertEqual(budget_line("F", 100000, 100001)["status"], "over")
        zero = budget_line("F", 0, 100)
        self.assertEqual((zero["status"], zero["percent"]), ("over", None))

    def test_change(self):
        self.assertEqual(change(10, 0), "new")
        self.assertEqual(change(0, 0), "0.0")
        self.assertEqual(change(50, -100), "150.0")
        self.assertEqual(change(0, 100), "-100.0")

    def test_goal_ceiling(self):
        g = goal_view({"id": "g", "name": "x", "target": 100000, "saved": 0, "monthly": 30000}, "2026-11")
        self.assertEqual((g["months_remaining"], g["projected_month"]), (4, "2027-03"))

    def test_sample_worked_example(self):
        r = build_report(sample_dataset())
        self.assertEqual((r["kpis"]["income"], r["kpis"]["expenses"], r["kpis"]["net"]),
                         ("5000.00", "2206.54", "2793.46"))
        self.assertEqual(r["alerts"], ["Transport is over budget by 15.00", "Housing is at 100.0% of its budget",
                                       "Food is at 97.6% of its budget"])

    def test_no_float_in_money_modules(self):
        for name in ("money", "report", "validate", "listing", "csvio", "recurring"):
            with open(os.path.join(ROOT, "spendwise", f"{name}.py"), encoding="utf-8") as f:
                tree = ast.parse(f.read())
            for node in ast.walk(tree):
                line = getattr(node, "lineno", 0)
                self.assertFalse(isinstance(node, ast.Constant) and isinstance(node.value, float),
                                 f"float literal in {name}.py line {line}")
                self.assertFalse(isinstance(node, ast.Call) and getattr(node.func, "id", "") == "float",
                                 f"float() call in {name}.py line {line}")
                self.assertFalse(isinstance(node, ast.Div), f"true division in {name}.py")


class CsvTests(unittest.TestCase):
    def test_quoting_round_trip(self):
        tx = [{"id": "1", "date": "2026-11-01", "description": 'a, "b"', "category": "Food", "cents": 150,
               "type": "expense", "note": "line1\nline2"}]
        result = preview_import(export_csv(tx), [], None)
        self.assertEqual(result["errors"], [])
        self.assertEqual(result["valid"][0]["description"], 'a, "b"')
        self.assertEqual(result["valid"][0]["note"], "line1\nline2")

    def test_blank_lines_are_skipped_but_counted(self):
        text = "date,description,category,amount,type\n\n2026-13-01,x,Food,1.00,expense\n"
        self.assertEqual(preview_import(text, [], None)["errors"][0]["row"], 3)

    def test_extra_columns_ignored(self):
        text = "date,description,category,amount,type,extra\n2026-11-01,x,Food,1.00,expense,zzz\n"
        self.assertEqual(len(preview_import(text, [], None)["valid"]), 1)


if __name__ == "__main__":
    unittest.main()
