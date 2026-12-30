import sqlite3
import unittest
from contextlib import closing

import pandas as pd

from activity import ROOT, compare


class ActivityChecks(unittest.TestCase):
    def test_boundaries_and_missing(self):
        with closing(sqlite3.connect(":memory:")) as db:
            db.executescript((ROOT / "schema.sql").read_text())
            db.execute("INSERT INTO app VALUES (2739990,'global')")
            for i, (prior, delta) in enumerate(
                [(0, 0), (1, 1), (599, 599), (600, 600), (700, None)]
            ):
                db.execute("INSERT INTO review VALUES (2739990,?,0)", (i,))
                for wave, gain in [("sep26", 0), ("dec26", delta)]:
                    if gain is not None:
                        db.execute(
                            """INSERT INTO observation(app_id,review_id,wave,lang,recommended,at_min,total_min,recent_min,helpful,funny,replies)
                        VALUES(2739990,?,?,'en',1,10,?,?,0,0,0)""",
                            (i, wave, prior + 10 + gain, gain),
                        )
            d = pd.read_sql_query((ROOT / "activity.sql").read_text(), db)
            self.assertEqual(d.prior_band.str[0].tolist(), list("ABBCC"))
            self.assertEqual(d.increased.sum(), 3)
            self.assertEqual(d.extra_10h.sum(), 1)
            self.assertEqual(d.increased.count(), 4)

    def test_standardization(self):
        d = pd.DataFrame(
            {
                "group": [0, 0, 0, 1, 1, 1],
                "baseline_vote": [0, 0, 1, 0, 1, 1],
                "y": [0, 0, 0, 1, 1, 1],
            }
        )
        r = compare(d, "group", "y")
        self.assertAlmostEqual(r[4], -100 / 3)
        self.assertEqual(r[5:8], [50, 50, 0])
        with self.assertRaises(ValueError):
            compare(d.drop(2), "group", "y")
