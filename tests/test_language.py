import unittest

import pandas as pd

from language import OUT, script


class LanguageTests(unittest.TestCase):
    def test_script(self):
        self.assertEqual(script("tiles 和牌"), "han_present")
        self.assertEqual(script("pin yin"), "latin_no_han")
        self.assertEqual(script("!!"), "other")

    def test_time(self):
        a = pd.read_csv(OUT / "language_timeline_all.csv")
        self.assertEqual(a.n.sum(), 582)
        self.assertEqual(a.positive.sum(), 276)
        self.assertTrue(a.query("period=='since'").played_since.isna().all())
        self.assertEqual(a.played_since.sum(), 288)

    def test_coverage(self):
        a = pd.read_csv(OUT / "language_activity.csv")
        self.assertEqual(
            a[["baseline", "matched", "increase", "recent"]].sum().tolist(),
            [2000, 1979, 1131, 559],
        )

    def test_contrast(self):
        a = pd.read_csv(OUT / "language_models.csv")
        self.assertAlmostEqual(
            a.query("outcome=='increase' and spec=='raw'").gap_pp.item(),
            100 * (91 / 170 - 76 / 185),
            places=5,
        )
        self.assertTrue((a.holm_all >= a.holm_two).all())
        weights = pd.read_csv(OUT / "language_bands.csv").groupby("lang").weight.sum()
        for x in weights:
            self.assertAlmostEqual(x, 1)
