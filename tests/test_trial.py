import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from product_view import main
from text_trial import folds, predict


class Trial(unittest.TestCase):
    def test_duplicate_group(self):
        d = pd.DataFrame(
            {"key": list("aabcdefghij"), "batch": "first100", "label": "no"}
        )
        v = folds(d, 7)
        self.assertEqual(v[0], v[1])
        self.assertEqual(len(set(v)), 5)

    def test_intercept(self):
        x = np.zeros((8, 10))
        p = predict(x, np.array([0] * 6 + [1] * 2), x)
        np.testing.assert_allclose(p, 0.25, atol=1e-5)

    def test_offline(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "report.html"
            main(f)
            html = f.read_text()
            self.assertEqual(html.count('class="bar"'), 20)
            self.assertEqual(html.count('type="radio"'), 4)
            self.assertNotIn("https://", html)
            self.assertNotIn("Experienced critics", html)
            for val in ["203 of those 209", "46 / 64", "27 / 64", "101 / 166", "63.2%"]:
                self.assertIn(val, html)
