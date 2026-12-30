import unittest

import pandas as pd

from evaluate_holdout import evaluate


class HoldoutTest(unittest.TestCase):
    def test_uncertain(self):
        d = pd.DataFrame(
            {
                "label": ["yes", "yes", "no", "no", "uncertain"],
                "broad": [True, False, True, False, True],
            }
        )
        r = evaluate(d, "broad")
        self.assertEqual(
            [r[k] for k in ["n", "tp", "fp", "fn", "tn", "uncertain_hits"]],
            [4, 1, 1, 1, 1, 1],
        )
        self.assertEqual(r["f1"], 0.5)

    def test_no_hits(self):
        d = pd.DataFrame({"label": ["yes", "no"], "broad": [False, False]})
        r = evaluate(d, "broad")
        self.assertIsNone(r["precision"])
        self.assertEqual(r["recall"], 0)
        self.assertNotIn("f1_lo", r)
