"""Unit tests for the tricky logic: python -m unittest discover -s tests"""
import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import api  # noqa: E402
import engine  # noqa: E402
import importer  # noqa: E402
import sample  # noqa: E402
import validation  # noqa: E402


class Helpers(unittest.TestCase):
    def test_half_up_and_ceil(self):
        self.assertEqual(engine.half_up_div(1355 * 10, 100), 136)
        self.assertEqual(engine.half_up_div(5, 10), 1)
        self.assertEqual(engine.half_up_div(4, 10), 0)
        self.assertEqual(engine.ceil_div(61, 60), 2)
        self.assertEqual(engine.ceil_div(60, 60), 1)

    def test_money(self):
        self.assertEqual(engine.money(5), "0.05")
        self.assertEqual(engine.money(-136), "-1.36")
        self.assertEqual(engine.money(100000), "1000.00")

    def test_cycles(self):
        self.assertEqual(engine.cycle_bounds("2028-02"), ("2028-02-01", "2028-02-29", 29))
        self.assertEqual(engine.cycle_bounds("2026-02")[2], 28)
        self.assertEqual(engine.add_months("2026-01", -1), "2025-12")
        self.assertEqual(engine.add_months("2026-12", 1), "2027-01")

    def test_months_between(self):
        self.assertEqual(engine.months_between("2024-10-01", "2026-10-01"), 24)
        self.assertEqual(engine.months_between("2024-10-02", "2026-10-01"), 23)

    def test_percent_and_gb(self):
        self.assertEqual(engine.tenths(64, 5120), "1.3")
        self.assertEqual(engine.gb(5632), "5.50")

    def test_vat_half_up(self):
        from decimal import Decimal
        self.assertEqual(engine.vat_of(1010, Decimal(5)), 51)
        self.assertEqual(engine.vat_of(2529, Decimal(20)), 506)


class Engine(unittest.TestCase):
    def setUp(self):
        self.account = sample.sample_account()
        self.book = engine.Book(self.account)
        self.sam = self.book.lines["0700 555 0101"]

    def test_fee_lines_sam_october(self):
        fl = engine.fee_lines(self.sam, "2026-10")
        self.assertEqual([f["cents"] for f in fl], [645, 710])
        self.assertEqual([f["days"] for f in fl], [20, 11])

    def test_voice_per_call(self):
        s = engine.summarize(self.book.records(self.sam["msisdn"], "2026-10"))
        self.assertEqual(s["minutes"], 164)
        self.assertEqual(s["z2_minutes"], 4)

    def test_usage_list_charges_follow_allowance(self):
        sam = {**self.sam, "plan_history": [{"plan": "start5", "from": "2023-02-01"}]}
        acc = {**self.account, "lines": [sam, self.account["lines"][1]]}
        out = engine.usage_list(engine.Book(acc), sam, "2026-08", "2026-11-20")
        charged = [r for r in out["records"] if r["charge"]]
        self.assertTrue(charged)
        self.assertEqual(sum(1 for r in out["records"] if r["counted"]), 3)

    def test_usage_list_zone2(self):
        out = engine.usage_list(self.book, self.sam, "2026-10", "2026-11-20")
        z2 = [r for r in out["records"] if not r["counted"]]
        self.assertEqual(len(z2), 5)
        self.assertTrue(all(r["charge"] for r in z2))

    def test_plan_change_replaces_same_date(self):
        res = engine.plan_change(self.book, self.sam, "max", "2026-11-20", "2026-11-20")
        hist = res["account"]["lines"][0]["plan_history"]
        self.assertEqual(hist[-1], {"plan": "max", "from": "2026-11-20"})
        again = engine.plan_change(engine.Book(res["account"]), res["account"]["lines"][0], "start5", "2026-11-20", "2026-11-20")
        self.assertEqual(len(again["account"]["lines"][0]["plan_history"]), len(hist))

    def test_account_not_mutated(self):
        before = repr(self.account)
        engine.add_addon(self.book, self.sam, "talk_500", "2026-11")
        engine.plan_change(self.book, self.sam, "max", "2026-11-20", "2026-11-20")
        self.assertEqual(repr(self.account), before)


class Csv(unittest.TestCase):
    def setUp(self):
        self.account = sample.sample_account()

    def test_bom_crlf_and_quotes(self):
        text = '﻿timestamp,line,type,zone,quantity\r\n"2026-11-19T08:30:00","0700 555 0101",data,home,5\r\n'
        summary, recs = importer.preview(self.account, text)
        self.assertEqual(summary["valid"], 1)
        self.assertEqual(recs[0]["quantity"], 5)

    def test_header_case_and_spaces(self):
        text = "Timestamp, Line ,TYPE,zone,Quantity\n2026-11-19T08:30:00,0700 555 0101,sms,home,1\n"
        self.assertEqual(importer.preview(self.account, text)[0]["valid"], 1)

    def test_unicode_digits_rejected(self):
        text = "timestamp,line,type,zone,quantity\n2026-11-19T08:30:00,0700 555 0101,sms,home,٣\n"
        self.assertEqual(len(importer.preview(self.account, text)[0]["errors"]), 1)


class Validation(unittest.TestCase):
    def test_dates(self):
        self.assertTrue(validation.real_date("2028-02-29"))
        self.assertFalse(validation.real_date("2026-02-29"))
        self.assertFalse(validation.real_date("2026-1-1"))
        self.assertTrue(validation.real_cycle("2026-12"))
        self.assertFalse(validation.real_cycle("2026-00"))

    def test_bool_quantity_rejected(self):
        acc = sample.sample_account()
        acc["usage"][0]["quantity"] = True
        self.assertTrue(validation.check_account(acc))

    def test_sample_is_valid(self):
        self.assertEqual(validation.check_account(sample.sample_account()), [])


class Api(unittest.TestCase):
    def test_non_object_body(self):
        self.assertEqual(api.dispatch("/api/bill", None)[0], 400)
        self.assertEqual(api.dispatch("/api/bill", [])[0], 400)

    def test_methods(self):
        self.assertEqual(api.dispatch("/api/bill", None, "GET")[0], 405)
        self.assertEqual(api.dispatch("/healthz", {}, "POST")[0], 405)

    def test_performance_guard(self):
        acc = sample.sample_account()
        acc["usage"] = [{"timestamp": f"2026-10-{1 + i % 28:02d}T12:00:00", "line": "0700 555 0101",
                         "type": ("data", "voice", "sms")[i % 3], "zone": "home", "quantity": 1 + i % 99}
                        for i in range(10000)]
        t = time.perf_counter()
        self.assertEqual(api.dispatch("/api/bill", {"account": acc, "cycle": "2026-10"})[0], 200)
        self.assertEqual(api.dispatch("/api/overview", {"account": acc, "line": "0700 555 0101", "as_of": "2026-10-20"})[0], 200)
        self.assertLess(time.perf_counter() - t, 0.6)


if __name__ == "__main__":
    unittest.main()
