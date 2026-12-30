"""Independently check the vote and time cross-tab, exporting counts only."""

import sqlite3
import sys
from contextlib import closing
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent


def run(base):
    with closing(
        sqlite3.connect(
            (base / "analysis.sqlite").resolve().as_uri() + "?mode=ro", uri=True
        )
    ) as db:
        summary = pd.read_sql_query((ROOT / "vote_followup.sql").read_text(), db)
        d = pd.read_sql_query(
            """SELECT review_id,wave,recommended,total_min,recent_min
            FROM observation WHERE app_id=2739990 AND wave IN ('sep26','dec26')""",
            db,
        )
    a = d.query("wave=='sep26' and recommended==0").merge(
        d.query("wave=='dec26'"), how="left", on="review_id", validate="one_to_one"
    )
    change = a.total_min_y - a.total_min_x
    assert len(a) == 461 and change.count() == 453 and change.dropna().min() >= 0
    assert a.recommended_y.isna().equals(change.isna())
    assert a.recent_min_y.notna().equals(change.notna())
    a["change_band"] = (
        pd.cut(
            change,
            [-1, 0, 599, float("inf")],
            labels=["no increase", "1-599 minutes", "600+ minutes"],
        )
        .astype("object")
        .fillna("unmatched")
    )
    a["neg"] = a.recommended_y.eq(0)
    a["pos"] = a.recommended_y.eq(1)
    a["active_neg"] = a.neg & a.recent_min_y.gt(0)
    check = (
        a.groupby("change_band")
        .agg(
            reviews=("review_id", "size"),
            matched=("recommended_y", "count"),
            negative_dec=("neg", "sum"),
            positive_dec=("pos", "sum"),
            negative_recent=("active_neg", "sum"),
        )
        .reset_index()
    )
    pd.testing.assert_frame_equal(summary, check, check_dtype=False)
    assert [int(a.loc[m, "neg"].sum()) for m in [change > 0, change >= 600]] == [
        203,
        90,
    ]
    summary.to_csv(ROOT / "results/vote_followup.csv", index=False)
    print(summary.to_string(index=False))


if __name__ == "__main__":
    run(Path(sys.argv[1]))
