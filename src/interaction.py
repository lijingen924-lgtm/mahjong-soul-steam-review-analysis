"""Exploratory tests for heterogeneity in activity by vote and review-time hours."""

import sqlite3
import sys
from contextlib import closing
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy.stats import chi2
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.proportion import confint_proportions_2indep

OUT = Path(__file__).resolve().parent / "results"


def classify(delta, recent):
    if not (delta >= recent).all() or not (recent >= 0).all():
        raise ValueError("Missing or inconsistent window totals")
    return np.select(
        [(delta == 0), (recent == 0), (delta == recent)],
        ["neither", "earlier_only", "recent_only"],
        default="both",
    )


def run(base):
    with closing(
        sqlite3.connect(
            (base / "analysis.sqlite").resolve().as_uri() + "?mode=ro", uri=True
        )
    ) as db:
        d = pd.read_sql_query(
            """SELECT a.review_id,a.band,a.at_min,a.total_min-a.at_min AS prior,a.lang,
        strftime('%Y-%m',a.created_utc,'unixepoch') AS month,1-f.baseline_vote AS negative,
        f.delta_min,f.recent_min,f.at_shift,f.later_vote=f.baseline_vote AS same_vote
        FROM segments a JOIN followup f USING(app_id,review_id)
        WHERE a.wave='sep26' AND a.app_id=2739990 AND f.later_vote IS NOT NULL ORDER BY a.review_id""",
            db,
        )
    assert len(d) == 1979 and d.review_id.is_unique
    d["window"] = classify(d.delta_min, d.recent_min)
    counts = pd.crosstab(d.negative, d.window)[
        ["neither", "earlier_only", "recent_only", "both"]
    ]
    assert counts.loc[1].tolist() == [244, 108, 2, 99]
    assert counts.loc[0].tolist() == [604, 464, 11, 447]
    counts.to_csv(OUT / "windows_by_vote.csv")
    d["language"] = d.lang.where(d.lang.map(d.lang.value_counts()) >= 50, "other")
    d["prior_band"] = pd.cut(d.prior, [-1, 0, 599, np.inf], labels=False)
    d["increase"] = d.delta_min.gt(0)
    d["recent"] = d.recent_min.gt(0)
    d["hour"] = d.recent_min.ge(60)
    d["both"] = d.window.eq("both")
    d["ten_hours"] = d.delta_min.ge(600)
    rows = []
    cells = []
    for name, g in [
        ("primary", d),
        ("prior_adjusted", d),
        ("stable", d[d.same_vote.eq(1) & d.at_shift.eq(0)]),
    ]:
        for y in ["increase", "recent", "both", "hour", "ten_hours"]:
            t = g.assign(y=g[y].astype(int))
            controls = " + C(language) + C(month)" + (
                " + C(prior_band)" if name == "prior_adjusted" else ""
            )
            fits = []
            for op in ["+", "*"]:
                model = smf.glm(
                    "y ~ negative " + op + " C(band)" + controls,
                    t,
                    family=sm.families.Binomial(),
                    missing="raise",
                ).fit()
                assert (
                    model.converged
                    and model.nobs == len(t)
                    and np.linalg.matrix_rank(model.model.exog) == len(model.params)
                )
                fits.append(model)
            lr = 2 * (fits[1].llf - fits[0].llf)
            assert fits[1].df_model - fits[0].df_model == 4
            rows.append([name, y, len(t), lr, chi2.sf(lr, 4), max(abs(fits[1].params))])
            if name == "primary":
                for band, b in t.groupby("band"):
                    a, c = [b.loc[b.negative == v, "y"] for v in [1, 0]]
                    lo, hi = confint_proportions_2indep(
                        a.sum(),
                        len(a),
                        c.sum(),
                        len(c),
                        method="newcomb",
                        compare="diff",
                    )
                    cells.append(
                        [
                            y,
                            band,
                            len(a),
                            a.sum(),
                            len(c),
                            c.sum(),
                            100 * (a.mean() - c.mean()),
                            100 * lo,
                            100 * hi,
                        ]
                    )
    results = pd.DataFrame(rows, columns=["spec", "outcome", "n", "lr", "p", "max_abs_coef"])
    results["holm_within_spec"] = results.groupby("spec").p.transform(
        lambda x: multipletests(x, method="holm")[1]
    )
    results["holm_all"] = multipletests(results.p, method="holm")[1]
    results.to_csv(OUT / "interactions.csv", index=False)
    print(results.round(5).to_string(index=False))
    pd.DataFrame(
        cells,
        columns=["outcome", "band", "neg_n", "neg_hits", "pos_n", "pos_hits", "raw_gap_pp", "low_pp", "high_pp"],
    ).round(4).to_csv(OUT / "interaction_cells.csv", index=False)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
