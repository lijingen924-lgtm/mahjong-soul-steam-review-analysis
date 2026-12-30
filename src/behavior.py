"""Historical cohort follow-up and independent descriptive checks."""

import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from statsmodels.stats.proportion import confint_proportions_2indep

from build import OUT


def run(base):
    c = sqlite3.connect(base / "analysis.sqlite")
    d = pd.read_sql_query(
        """SELECT f.*,a.at_min,a.lang,a.created_utc,b.updated_utc,
        b.recommended<>a.recommended AS vote_change
        FROM followup f JOIN segments a ON a.app_id=f.app_id AND a.review_id=f.review_id AND a.wave='sep26'
        LEFT JOIN observation b ON b.app_id=f.app_id AND b.review_id=f.review_id AND b.wave='dec26'""",
        c,
    )
    assert len(d) == 2000
    d["month"] = pd.to_datetime(d.created_utc, unit="s", utc=True).dt.strftime("%Y-%m")
    d["language"] = d.lang.where(d.lang.map(d.lang.value_counts()) >= 50, "other")
    d["negative"] = 1 - d.baseline_vote
    t = d[d.delta_min >= 0].copy()
    results = []
    for k, s in [
        ("any", t),
        ("60min", t),
        ("600min", t),
        ("stable_at_vote", t[(t.at_shift == 0) & (t.vote_change == 0)]),
        ("recent14", t[t.recent_min.notna()]),
    ]:
        z = s.copy()
        z["y"] = (
            z.recent_min.gt(0)
            if k == "recent14"
            else z.delta_min.ge({"60min": 60, "600min": 600}.get(k, 1))
        ).astype(int)
        a, b = [z[z.negative == v].y for v in [1, 0]]
        lo, hi = confint_proportions_2indep(
            a.sum(), len(a), b.sum(), len(b), method="newcomb", compare="diff"
        )
        model = smf.glm(
            "y~negative+C(band)+C(language)+C(month)", z, family=sm.families.Binomial()
        ).fit()
        assert model.converged and model.nobs == len(z)
        rates = [model.predict(z.assign(negative=i)).mean() for i in [1, 0]]
        results.append(
            [
                k,
                len(a),
                a.sum(),
                len(b),
                b.sum(),
                100 * (a.mean() - b.mean()),
                100 * lo,
                100 * hi,
                100 * (rates[0] - rates[1]),
                np.exp(model.params.negative),
                *np.exp(model.conf_int().loc["negative"]),
            ]
        )
    res = pd.DataFrame(
        results,
        columns="outcome neg_n neg_hits pos_n pos_hits raw_pp low_pp high_pp adjusted_pp adj_OR or_low or_high".split(),
    )
    print(res.round(4).to_string(index=False))
    res.to_csv(OUT / "behavior.csv", index=False)
    print("Missing-outcome extremes, pp")
    print(100 * (209 / 461 - (922 + 13) / 1539), 100 * ((209 + 8) / 461 - 922 / 1539))
    counts = pd.read_sql_query(
        """SELECT app_id,lang,band,created_utc,updated_utc,body,recommended,at_min,total_min,recent_min,last_play
        FROM segments WHERE wave='dec26'""",
        c,
    )
    counts["month"] = pd.to_datetime(
        counts.created_utc, unit="s", utc=True
    ).dt.strftime("%Y-%m")
    counts["blank"] = counts.body.fillna("").str.strip().eq("")
    counts["edited"] = counts.updated_utc > counts.created_utc
    counts["norm"] = (
        counts.body.fillna("")
        .str.lower()
        .str.replace(r"\s+", " ", regex=True)
        .str.strip()
    )
    counts["repeated"] = (
        counts.duplicated(["app_id", "norm"], keep=False) & ~counts.blank
    )
    counts["last_unknown"] = counts.last_play.fillna(0).eq(0)
    counts["no_update"] = counts.updated_utc.isna()
    counts["bad_update"] = counts.updated_utc < counts.created_utc
    counts["over14"] = counts.recent_min > 20160
    counts["over_total"] = counts.recent_min > counts.total_min
    counts["year"] = counts.month.str[:4]
    counts.groupby("app_id")[
        [
            "blank",
            "edited",
            "repeated",
            "last_unknown",
            "no_update",
            "bad_update",
            "over14",
            "over_total",
        ]
    ].sum().to_csv(OUT / "quality.csv")
    counts.groupby(["app_id", "year"]).recommended.agg(["size", "sum", "mean"]).to_csv(
        OUT / "annual.csv"
    )
    counts.groupby(["app_id", "lang"]).recommended.agg(["size", "sum", "mean"]).to_csv(
        OUT / "languages.csv"
    )
    same = counts[counts.month.between("2024-08", "2026-11")]
    for name, q in [
        ("aligned", same),
        ("unedited", same[~same.edited]),
        ("nonrepeated", same[~same.repeated & ~same.blank]),
    ]:
        q.groupby(["app_id", "band"]).recommended.agg(["size", "sum", "mean"]).to_csv(
            OUT / (name + ".csv")
        )
    print(pd.read_csv(OUT / "quality.csv").to_string(index=False))
    print(pd.read_csv(OUT / "aligned.csv").to_string(index=False))
    c.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]))
