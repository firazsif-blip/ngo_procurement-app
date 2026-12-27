import unittest
from types import SimpleNamespace as NS

from ngo_procurement.rules import check_tiers, resolve


def tier(limit, method, role):
    return NS(up_to_amount=limit, procurement_method=method, approver_role=role)


TIERS = [tier(1000, "Direct Purchase", "A"), tier(0, "Open Tender", "B")]


class TestRules(unittest.TestCase):
    def test_boundaries(self):
        self.assertEqual(resolve(TIERS, 1000, None), ("Direct Purchase", "A"))
        self.assertEqual(resolve(TIERS, 1000.01, "Direct Purchase"), ("Open Tender", "B"))

    def test_overrides(self):
        self.assertEqual(resolve(TIERS, 10, "Open Tender"), ("Open Tender", "A"))
        self.assertEqual(resolve(TIERS, 10, "Sole Source"), ("Sole Source", "B"))

    def test_tier_validation(self):
        self.assertIsNone(check_tiers(TIERS))
        self.assertTrue(check_tiers([]))
        self.assertTrue(check_tiers(TIERS[:1]))
        self.assertTrue(check_tiers([TIERS[0], TIERS[0], TIERS[1]]))
