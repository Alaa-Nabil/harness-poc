import os
import random
import re
import unittest
from pathlib import Path

import server
import splitfair as sf


class Money(unittest.TestCase):
    def test_parse_and_format(self):
        for text, cents in [("0", 0), ("12.5", 1250), ("12.50", 1250), ("0.01", 1), ("1000000.00", 100_000_000)]:
            self.assertEqual(sf.parse_cents(text), cents)
        self.assertEqual(sf.format_cents(1250), "12.50")
        self.assertEqual(sf.format_cents(-5), "-0.05")
        self.assertEqual(sf.format_cents(0), "0.00")

    def test_parse_rejects(self):
        for bad in ["", "abc", "-1.00", "1,5", "1.234", ".5", "1e3", 12.5, None, 12]:
            with self.assertRaises(ValueError):
                sf.parse_cents(bad)

    def test_round_trip(self):
        for c in [0, 1, 99, 100, 101, 123456789]:
            self.assertEqual(sf.parse_cents(sf.format_cents(c)), c)


class Splits(unittest.TestCase):
    def test_equal_examples(self):
        self.assertEqual(sf.split_equal(1000, 3), [334, 333, 333])
        self.assertEqual(sf.split_equal(1, 3), [1, 0, 0])

    def test_weighted_examples(self):
        self.assertEqual(sf.split_weighted(1000, [2, 1]), [667, 333])
        self.assertEqual(sf.split_weighted(10000, [1, 6, 6]), [769, 4616, 4615])

    def test_split_invariants(self):
        rnd = random.Random(1)
        for _ in range(2000):
            c = rnd.randint(1, 10_000_000)
            n = rnd.randint(1, 20)
            eq = sf.split_equal(c, n)
            self.assertEqual(sum(eq), c)
            self.assertLessEqual(max(eq) - min(eq), 1)
            w = [rnd.randint(1, 100) for _ in range(n)]
            ws = sf.split_weighted(c, w)
            self.assertEqual(sum(ws), c)
            for share, weight in zip(ws, w):  # within one cent of the exact proportion
                self.assertLess(abs(share * sum(w) - c * weight), sum(w))


class Settlement(unittest.TestCase):
    def test_invariants(self):
        rnd = random.Random(2)
        for _ in range(500):
            n = rnd.randint(2, 20)
            bal = [rnd.randint(-5000, 5000) for _ in range(n - 1)]
            bal.append(-sum(bal))
            pays = sf.settle_payments(bal)
            left = list(bal)
            for d, c, x in pays:
                self.assertNotEqual(d, c)
                self.assertGreater(x, 0)
                left[d] += x
                left[c] -= x
            self.assertEqual(left, [0] * n)
            k = sum(1 for b in bal if b)
            self.assertLessEqual(len(pays), max(k - 1, 0))

    def test_deterministic_tie_break(self):
        self.assertEqual(sf.settle_payments([-30, -30, 60]), [(0, 2, 30), (1, 2, 30)])
        self.assertEqual(sf.settle_payments([10, -10, 10, -10]), [(1, 0, 10), (3, 2, 10)])


class Design(unittest.TestCase):
    def test_no_floats_or_state_in_core(self):
        src = Path(sf.__file__).read_text()
        self.assertIsNone(re.search(r"\bfloat\b|\bDecimal\b|\bopen\(|\bglobal\b", src))

    def test_port_from_environment(self):
        old = os.environ.get("PORT")
        try:
            os.environ["PORT"] = "12345"
            self.assertEqual(server.get_port(), 12345)
            os.environ["PORT"] = "junk"
            self.assertEqual(server.get_port(), 8000)
            del os.environ["PORT"]
            self.assertEqual(server.get_port(), 8000)
        finally:
            if old is not None:
                os.environ["PORT"] = old

    def test_validation_reports_all_errors(self):
        with self.assertRaises(sf.ValidationFailed) as cm:
            sf.settle({"group": ["A"], "expenses": [{"description": "", "amount": 1, "payer": "Z", "split": {}}]})
        paths = {e["path"] for e in cm.exception.errors}
        self.assertTrue({"group", "expenses[0].description", "expenses[0].amount", "expenses[0].payer",
                         "expenses[0].split.type"} <= paths)


if __name__ == "__main__":
    unittest.main()
