import unittest

import numpy as np
import pandas as pd

from interaction import OUT, classify


class WindowTests(unittest.TestCase):
    def test_boundaries(self):
        self.assertEqual(
            classify(np.array([0, 1, 1, 2]), np.array([0, 0, 1, 1])).tolist(),
            ["neither", "earlier_only", "recent_only", "both"],
        )

    def test_impossible(self):
        for a, b in [(1, 2), (1, -1), (np.nan, 1), (2, np.nan)]:
            with self.assertRaises(ValueError):
                classify(np.array([a]), np.array([b]))

    def test_reconcile(self):
        w = pd.read_csv(OUT / "windows_by_vote.csv", index_col=0)
        self.assertEqual(w.sum(axis=1).to_dict(), {0: 1526, 1: 453})
        self.assertEqual((w.recent_only + w.both).sum(), 559)
        c = pd.read_csv(OUT / "interaction_cells.csv").groupby("outcome").sum(numeric_only=True)
        self.assertEqual(c.loc["both", "neg_hits"], w.loc[1, "both"])
        self.assertTrue((c.neg_n + c.pos_n == 1979).all())

    def test_holm(self):
        r = pd.read_csv(OUT / "interactions.csv")
        self.assertEqual(len(r), 15)
        self.assertTrue((r.holm_all >= r.holm_within_spec).all())
        self.assertAlmostEqual(r.holm_all.min(), 15 * r.p.min())
