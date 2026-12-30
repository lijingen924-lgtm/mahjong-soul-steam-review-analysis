import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from annotate import flag, score
from build import SCHEMA, query_list, read_pages
from collect import collect


class Checks(unittest.TestCase):
    def setUp(self):
        self.c = sqlite3.connect(":memory:")
        self.c.execute("pragma foreign_keys=on")
        self.c.executescript(SCHEMA)
        self.c.execute("insert into app values(1,'test')")

    def tearDown(self):
        self.c.close()

    def add(self, r, m, w="sep26", total=12000):
        self.c.execute("insert or ignore into review values(1,?,1700000000)", (r,))
        self.c.execute(
            "insert into observation values(1,?,?,NULL,NULL,'en',NULL,0,?,?,NULL,NULL,0,0,0)",
            (r, w, m, total),
        )

    def test_boundaries(self):
        for r, m in enumerate([0, 599, 600, 1500, 4500, 12000, None]):
            self.add(r, m)
        self.assertEqual(
            [
                x[0][:2]
                for x in self.c.execute("select band from segments order by review_id")
            ],
            ["01", "01", "02", "03", "04", "05", "un"],
        )

    def test_constraints(self):
        self.add(1, 1)
        with self.assertRaises(sqlite3.IntegrityError):
            self.add(1, 2)
        with self.assertRaises(sqlite3.IntegrityError):
            self.add(2, -1)
        with self.assertRaises(sqlite3.IntegrityError):
            self.c.execute("insert into review values(99,3,1)")

    def test_followup(self):
        self.add(1, 10)
        self.add(2, 10)
        self.add(2, 20, "dec26", 12001)
        r = self.c.execute(dict(query_list())["followup_summary"]).fetchone()
        self.assertEqual(r[1:9], (2, 1, 1, 1, 0, 0, 1, 100.0))

    def test_multiple_annotations(self):
        self.add(1, 10)
        for x in ["a", "b"]:
            self.c.execute(
                "insert into annotation values(1,1,'sep26',?,'v1','no')", (x,)
            )
        self.assertEqual(
            self.c.execute("select count(*) from segments").fetchone()[0], 1
        )

    def test_screen(self):
        self.assertTrue(flag("系统在控牌"))
        self.assertFalse(flag("今天立直后自摸了"))
        s = score(
            pd.DataFrame(
                {"label": ["yes", "no", "uncertain"], "flag": [False, False, True]}
            )
        )
        self.assertEqual(s["recall"], 0)
        self.assertIsNone(s["precision"])

    def test_pagination(self):
        a = {"steamid": "1"}
        row = dict(
            author=a,
            recommendationid="1",
            voted_up=True,
            language="english",
            timestamp_created=1,
            votes_up=0,
            votes_funny=0,
            comment_count=0,
        )
        pages = [
            dict(cursor="a", query_summary=dict(total_reviews=2), reviews=[row]),
            dict(cursor="b", reviews=[row, dict(row, recommendationid="2")]),
            dict(query_summary=dict(num_reviews=0)),
        ]
        with (
            tempfile.TemporaryDirectory() as folder,
            patch("requests.Session.get") as get,
            patch("time.sleep"),
        ):
            get.return_value.json.side_effect = [dict(response=p) for p in pages]
            collect(1, Path(folder) / "dec")
            collect(1, Path(folder) / "dec")
            self.assertEqual(get.call_count, 3)
            data, _, m = read_pages(Path(folder), 1)
            self.assertTrue(m["end_observed"])
            self.assertEqual((len(data), m["raw"]), (2, 3))


if __name__ == "__main__":
    unittest.main()
