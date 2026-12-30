"""Exploratory follow-up by accumulated Steam minutes. Aggregate output only."""

import sqlite3
import sys
from contextlib import closing
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from statsmodels.stats.proportion import confint_proportions_2indep

ROOT = Path(__file__).resolve().parent


def run(base):
    with closing(
        sqlite3.connect(
            (base / "analysis.sqlite").resolve().as_uri() + "?mode=ro", uri=True
        )
    ) as db:
        d = pd.read_sql_query(
            """SELECT a.review_id,a.band,a.total_min AS sep_min,
        a.total_min-a.at_min AS prior,a.lang,strftime('%Y-%m',a.created_utc,'unixepoch') AS month,
        f.baseline_vote AS vote,f.delta_min,f.recent_min,f.delta_min-f.recent_min AS earlier
        FROM segments a JOIN followup f USING(app_id,review_id)
        WHERE a.wave='sep26' AND a.app_id=2739990 AND f.later_vote IS NOT NULL""",
            db,
        )
    assert len(d) == 1979 and d.review_id.is_unique
    assert (d[["sep_min", "prior", "earlier", "recent_min"]] >= 0).all().all()
    d["sep_band"] = pd.cut(
        d.sep_min, [-1, 599, 1499, 4499, 11999, np.inf], labels=sorted(d.band.unique())
    )
    d["prior_band"] = pd.cut(d.prior, [-1, 0, 599, np.inf], labels=False)
    d["language"] = d.lang.where(d.lang.map(d.lang.value_counts()) >= 50, "other")
    d["early"] = d.earlier.gt(0)
    d["recent"] = d.recent_min.gt(0)
    d["both"] = d.early & d.recent
    d["hour"] = d.recent_min.ge(60)
    d["both_hour"] = d.hour & d.earlier.ge(60)
    d["active_minutes"] = d.recent_min.where(d.recent)
    d["any_play"] = d.delta_min.gt(0)
    assert (d.any_play == (d.early | d.recent)).all()
    assert d.groupby("vote").any_play.sum().tolist() == [209, 922]
    tables = []
    for col in ["band", "sep_band", "vote"]:
        t = d.groupby(col, observed=True).agg(
            n=("vote", "size"),
            positive=("vote", "sum"),
            added=("any_play", "sum"),
            earlier=("early", "sum"),
            recent=("recent", "sum"),
            both=("both", "sum"),
            recent_60=("hour", "sum"),
            both_60=("both_hour", "sum"),
            active_median_min=("active_minutes", "median"),
        )
        t["recent_pct"] = 100 * t.recent / t.n
        t["both_pct"] = 100 * t.both / t.n
        t["recent_60_pct"] = 100 * t.recent_60 / t.n
        t["recent_given_earlier_pct"] = 100 * t.both / t.earlier
        tables.append(t.rename_axis("group").reset_index().assign(grouping=col))
    out = pd.concat(tables, ignore_index=True)
    for endpoint in ["recent", "hour"]:
        z = d.assign(y=d[endpoint].astype(int))
        fit = smf.glm(
            "y ~ C(band)+vote+C(language)+C(month)+C(prior_band)",
            z,
            family=sm.families.Binomial(),
        ).fit()
        assert (
            fit.converged
            and fit.nobs == len(d)
            and np.linalg.matrix_rank(fit.model.exog) == len(fit.params)
        )
        rates = {b: 100 * fit.predict(z.assign(band=b)).mean() for b in d.band.unique()}
        out["std_" + endpoint + "_pct"] = out.group.map(rates).where(
            out.grouping == "band"
        )
    a, b = [d.loc[(d.vote == v) & d.early, "recent"] for v in [0, 1]]
    lo, hi = confint_proportions_2indep(
        a.sum(), len(a), b.sum(), len(b), method="newcomb", compare="diff"
    )
    assert (len(a), int(a.sum()), len(b), int(b.sum())) == (207, 99, 911, 447)
    print(
        "Earlier-active subset, negative minus positive, pp",
        100 * (a.mean() - b.mean()),
        100 * lo,
        100 * hi,
    )
    existing = (
        pd.read_csv(ROOT / "results/activity_band.csv")
        .groupby("band")[["matched", "increased", "recent_active"]]
        .sum()
    )
    np.testing.assert_array_equal(
        existing.to_numpy(),
        out.loc[out.grouping == "band", ["n", "added", "recent"]].to_numpy(),
    )
    print(out.round(2).to_string(index=False))
    out.round(4).to_csv(ROOT / "results/engagement_windows.csv", index=False)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
