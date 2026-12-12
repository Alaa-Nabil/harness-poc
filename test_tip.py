import unittest


def calculate_tip(bill, tip_percent, people):
    """Same formula as calculateTip in index.html."""
    if bill < 0 or tip_percent < 0 or people < 1:
        return None
    tip = bill * tip_percent / 100
    return tip / people, (bill + tip) / people


class TipTest(unittest.TestCase):
    def test_single(self):
        self.assertEqual(calculate_tip(50, 20, 1), (10, 60))

    def test_split(self):
        tip, total = calculate_tip(100, 15, 3)
        self.assertAlmostEqual(tip, 5)
        self.assertAlmostEqual(total, 115 / 3)

    def test_zero_tip(self):
        self.assertEqual(calculate_tip(80, 0, 4), (0, 20))

    def test_invalid(self):
        self.assertIsNone(calculate_tip(10, 10, 0))
        self.assertIsNone(calculate_tip(-1, 10, 1))


if __name__ == "__main__":
    unittest.main()
