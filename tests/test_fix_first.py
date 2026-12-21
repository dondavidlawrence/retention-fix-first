import json
import re
import unittest

import pandas as pd

from fix_first.__main__ import FEATURED_SEED
from fix_first.analyze import MIN_GROUP, exposures, fix_first, group_table, shown_groups, turnover
from fix_first.compare import FEATURES, group_periods, run_comparison
from fix_first.page import build_page
from fix_first.simulate import featured_terminals, random_terminals, simulate

import numpy as np


class FeaturedTerminals(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.weekly = simulate(featured_terminals(), seed=FEATURED_SEED)

    def test_same_seed_same_fleet(self):
        again = simulate(featured_terminals(), seed=FEATURED_SEED)
        self.assertTrue(self.weekly.equals(again))

    def test_similar_turnover(self):
        north, south = turnover(self.weekly, "North"), turnover(self.weekly, "South")
        self.assertLessEqual(abs(north["turnover %"] - south["turnover %"]), 5)

    def test_different_first_fix(self):
        north, south = fix_first(self.weekly, "North"), fix_first(self.weekly, "South")
        self.assertEqual(north.issue, "pay")
        self.assertIn("Audit pay corrections", north.next_step)
        self.assertEqual(south.issue, "home_time")
        self.assertIn("home-time commitments", south.next_step)

    def test_small_groups_are_hidden_everywhere(self):
        sizes = shown_groups(self.weekly)
        small = sizes[~sizes["shown"]]
        self.assertGreater(len(small), 0)              # the demo includes groups too small to show
        for term in ("North", "South"):
            t = group_table(self.weekly, term)
            self.assertTrue((t["drivers"] >= MIN_GROUP).all())
            self.assertNotIn("Local", set(t["group"]))
            # Terminal totals add up from the shown groups only, so nothing can be backed out.
            self.assertEqual(turnover(self.weekly, term)["left"], t["left this year"].sum())

    def test_home_time_shares_add_up(self):
        for term in ("North", "South"):
            t = group_table(self.weekly, term)
            cols = [c for c in t.columns if c.endswith("%") and c not in ("turnover %", "week-to-week miles swing %")]
            self.assertTrue(((t[cols].sum(axis=1) - 100).abs() <= 2).all())

    def test_exposure_uses_only_earlier_weeks(self):
        w = self.weekly
        cut = 30
        full = exposures(w)
        early = exposures(w[w["week"] < cut])
        cols = ["home_time_bad", "pay_bad", "miles_bad", "dispatch_bad"]
        a = full[full["week"] < cut].set_index(["driver_id", "week"])[cols].sort_index()
        b = early.set_index(["driver_id", "week"])[cols].sort_index()
        self.assertTrue(a.equals(b))

    def test_page_names_no_driver(self):
        page = build_page(self.weekly, run_comparison(8))
        self.assertIsNone(re.search(r"(North|South)-[A-Z]{3}-\d", page))
        blob = page.split("const DATA = ")[1].split(";\nconst COLORS")[0]
        data = json.loads(blob)
        self.assertEqual([t["name"] for t in data["terminals"]], ["North", "South"])
        self.assertIn("Simulated data only", page)


class LaterBatch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.comp = run_comparison(12)

    def test_later_batch_is_separate(self):
        self.assertFalse(set(self.comp.train["terminal"]) & set(self.comp.later["terminal"]))

    def test_same_number_of_flags(self):
        later = self.comp.later
        self.assertEqual(later["rule_flag"].sum(), later["model_flag"].sum())
        per = later.groupby("period_start")[["rule_flag", "model_flag"]].sum()
        self.assertTrue((per["rule_flag"] == per["model_flag"]).all())

    def test_model_inputs_hide_the_answer(self):
        for leak in ("left_per_100_next8", "high_ahead", "main_issue", "terminal", "group"):
            self.assertNotIn(leak, FEATURES)

    def test_small_groups_left_out(self):
        self.assertTrue((self.comp.later["drivers"] >= MIN_GROUP).all())

    def test_reports_misses_and_false_flags(self):
        s = self.comp.summary
        self.assertTrue((s["missed"] > 0).all())
        self.assertTrue((s["false flags"] > 0).all())


class Periods(unittest.TestCase):
    def test_features_ignore_the_future(self):
        specs = random_terminals(3, np.random.default_rng(5), "X")
        w = simulate(specs, seed=5)
        full = group_periods(w, specs)
        s = 24
        early = group_periods(w[w["week"] < s], specs)
        a = full[full["period_start"] == s].set_index(["terminal", "group"])[FEATURES].sort_index()
        b = early[early["period_start"] == s].set_index(["terminal", "group"])[FEATURES].sort_index()
        pd.testing.assert_frame_equal(a, b)


if __name__ == "__main__":
    unittest.main()
