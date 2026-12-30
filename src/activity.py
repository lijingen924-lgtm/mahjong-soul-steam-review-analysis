"""Exploratory standardization of global Steam review follow-up."""

import sqlite3
import sys
from contextlib import closing
from pathlib import Path

import numpy as np
import pandas as pd
from statsmodels.stats.proportion import proportion_confint

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "results"


def compare(d, group, y):
    # Pooled stratum weights are fixed. Resample binary outcomes within each cell.
    cells = d.groupby([group, "baseline_vote"])[y].agg(["size", "mean"]).unstack()
    n = cells["size"].to_numpy()
    p = cells["mean"].to_numpy()
    if (
        list(cells["mean"].columns) != [0, 1]
        or np.isnan(n).any()
        or d[y].isna().any()
        or n.sum() != len(d)
    ):
        raise ValueError("Incomplete data or no common support")
    weights = n.sum(axis=1) / len(d)
    standardized = weights @ p
    raw = (n * p).sum(axis=0) / n.sum(axis=0)
    draws = (
        np.random.default_rng(20261228).binomial(
            n.astype(int), p, size=(20000, *p.shape)
        )
        / n
    )
    gaps = (draws[:, :, 0] - draws[:, :, 1]) @ weights
    return [
        len(d),
        int(n.min()),
        *(100 * raw),
        100 * (raw[0] - raw[1]),
        *(100 * standardized),
        100 * (standardized[0] - standardized[1]),
        *np.percentile(100 * gaps, [2.5, 97.5]),
    ]


def run(base):
    with closing(
        sqlite3.connect(
            (base / "analysis.sqlite").resolve().as_uri() + "?mode=ro", uri=True
        )
    ) as db:
        d = pd.read_sql_query((ROOT / "activity.sql").read_text(), db)
        check = pd.read_sql_query((ROOT / "activity_check.sql").read_text(), db)
        assert db.execute("pragma quick_check").fetchone() == ("ok",)
        assert not db.execute("pragma foreign_key_check").fetchall()
    assert (
        len(d) == 2000
        and d.review_id.is_unique
        and not d.prior_band.eq("unknown").any()
    )
    assert d.delta_min.isna().equals(d.later_vote.isna())
    z = d[d.later_vote.notna()].copy()
    assert (
        len(z) == 1979
        and (z.delta_min >= z.recent_min).all()
        and (z.recent_min >= 0).all()
    )
    legacy = pd.read_csv(OUT / "behavior.csv").set_index("outcome")
    for y, k in [
        ("increased", "any"),
        ("extra_10h", "600min"),
        ("recent_active", "recent14"),
    ]:
        assert (
            z.groupby("baseline_vote")[y].sum().tolist()
            == legacy.loc[k, ["neg_hits", "pos_hits"]].tolist()
        )
    for col in ["prior_band", "band"]:
        t = (
            d.groupby([col, "baseline_vote"])
            .agg(
                eligible=("review_id", "size"),
                matched=("delta_min", "count"),
                increased=("increased", "sum"),
                extra_10h=("extra_10h", "sum"),
                recent_active=("recent_active", "sum"),
                median_delta=("delta_min", "median"),
            )
            .reset_index()
        )
        for y in ["increased", "extra_10h", "recent_active"]:
            t[y + "_pct"] = 100 * t[y] / t.matched
            low, high = proportion_confint(t[y], t.matched, method="wilson")
            t[y + "_low"] = 100 * low
            t[y + "_high"] = 100 * high
        t.round(3).to_csv(OUT / ("activity_" + col + ".csv"), index=False)
    z["fine"] = pd.cut(z.prior_min, [-1, 0, 59, 599, 2999, np.inf], labels=False)
    z["joint"] = z.band.where(z.band.str[:2] < "03", "03 25+") + " / " + z.prior_band
    stable = z[(z.at_shift == 0) & (z.baseline_vote == z.later_vote)]
    assert len(stable) == 1925
    rows = []
    for sample, g in [("matched", z), ("stable", stable)]:
        for group in ["band", "prior_band", "fine", "joint"]:
            for y in ["increased", "extra_10h", "recent_active"]:
                rows.append([sample, group, y, *compare(g, group, y)])
    r = pd.DataFrame(
        rows,
        columns=[
            "sample",
            "grouping",
            "outcome",
            "n",
            "min_cell",
            "raw_neg",
            "raw_pos",
            "raw_gap_pp",
            "std_neg",
            "std_pos",
            "std_gap_pp",
            "low_pp",
            "high_pp",
        ],
    ).round(3)
    assert check.matched.tolist() == [453, 1526] and np.allclose(check.mass, 1)
    primary = r.query(
        "sample=='matched' and grouping=='prior_band' and outcome=='increased'"
    )
    np.testing.assert_allclose(
        check.standardized_pct, primary[["std_neg", "std_pos"]].values[0], atol=0.00051
    )
    r.to_csv(OUT / "activity_contrasts.csv", index=False)
    print(r.to_string(index=False))


if __name__ == "__main__":
    run(Path(sys.argv[1]))
