"""Boundary and separation checks for the approved screening policy."""
from pathlib import Path
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'src'))
import build_tiers_v1 as tiers


class TierRulesV1Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = json.loads((ROOT / 'config/tier_rules_v1.json').read_bytes())

    def classify(self, lead, confirmation, floor):
        return tiers.classify_priority(lead, confirmation, floor, self.config)

    def test_inclusive_boundaries_and_precedence(self):
        cases = [(1.5, 1.5, 1.0, 'P1'), (1.0, 1.0, .5, 'P2'),
                 (1.0, .99, 3, 'P3'), (1.0, 1.0, .49, 'P3'),
                 (.99, 5, 5, 'below_screen_cutoff')]
        for lead, confirmation, floor, expected in cases:
            with self.subTest(lead=lead, confirmation=confirmation, floor=floor):
                self.assertEqual(self.classify(lead, confirmation, floor), expected)

    def test_display_rounding_cannot_promote_a_market(self):
        self.assertEqual(self.classify(1.499999999999, 2, 2), 'P2')
        self.assertEqual(self.classify(2, 2, .999999999999), 'P2')
        self.assertEqual(self.classify(.999999999999, 2, 2), 'below_screen_cutoff')

    def test_every_reduced_model_must_support_the_floor(self):
        for values in [(1.1, 1.2, .4), (1.1, .4, 1.2), (.4, 1.1, 1.2)]:
            self.assertEqual(self.classify(2, 2, min(values)), 'P3')

    def base_row(self):
        return {'pop': 1000, 'pop_moe': 500, 'density': 19999,
                'sh_commute_car': .5, 'nbr_stores_0_3mi': 0,
                'contains_installation': False, 'jobs_stale_vintage': False,
                'lead_pred': 2, 'confirmation_pred': 2,
                'lead_no_food_pred': 2, 'claude_no_food_pred': 2, 'claude_expanded_pred': 2}

    def test_flag_cutoff_directions(self):
        r = self.base_row()
        f = tiers.derive_flags(r, self.config)
        self.assertFalse(f['population_quality_review'])  # exactly 50% does not trigger
        self.assertFalse(f['format_review'])  # exactly 50% car share does not trigger
        r.update(pop_moe=501, density=20000, lead_no_food_pred=1.5, nbr_stores_0_3mi=1)
        f = tiers.derive_flags(r, self.config)
        for flag in ['population_quality_review', 'format_review', 'sensitivity_shift_review', 'nearby_supply_review']:
            self.assertTrue(f[flag], flag)

    def test_missing_inputs_are_not_marked_passed(self):
        r = self.base_row()
        r.update(pop_moe=None, density=None, sh_commute_car=None)
        f = tiers.derive_flags(r, self.config)
        self.assertTrue(f['population_quality_review'])
        self.assertTrue(f['format_inputs_missing'])

    def test_review_flags_do_not_demote_priority(self):
        r = self.base_row()
        r.update(pop_moe=900, density=50000, sh_commute_car=.2,
                 nbr_stores_0_3mi=8, contains_installation=True, jobs_stale_vintage=True,
                 lead_no_food_pred=1.0)
        f = tiers.derive_flags(r, self.config)
        self.assertTrue(f['installation_review'])
        self.assertTrue(f['stale_jobs_review'])
        self.assertEqual(self.classify(2, 2, 1), 'P1')
        # Flags are kept as independent output fields; the classifier accepts gaps only.
        self.assertTrue(f['format_review'])


if __name__ == '__main__':
    unittest.main()
