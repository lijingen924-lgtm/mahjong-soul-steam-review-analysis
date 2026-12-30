"""Reconcile SQL with the original September tests and export band-level results only."""

import sqlite3
import sys
from contextlib import closing
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from patsy import dmatrix
from scipy.special import expit
from scipy.stats import chi2

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "results"


def run(base):
    with closing(
        sqlite3.connect(
            (base / "analysis.sqlite").resolve().as_uri() + "?mode=ro", uri=True
        )
    ) as db:
        d = pd.read_sql_query((ROOT / "portfolio.sql").read_text(), db)
    d["z"] = np.log1p(d.at_min / 60)
    d["positive"] = d.recommended * d.reviews
    d["matched_negative"] = (1 - d.recommended) * d.matched
    cols = [
        "reviews",
        "positive",
        "matched",
        "matched_negative",
        "active_critics",
        "critics_10h",
    ]
    t = d.groupby("band")[cols].sum()
    assert t.sum().tolist() == [2000, 1539, 1979, 453, 209, 92]
    expanded = d.loc[d.index.repeat(d.reviews)].reset_index(drop=True)

    def fit(term):
        model = smf.glm(
            "recommended ~ C(language_group)+C(month)+" + term,
            expanded,
            family=sm.families.Binomial(),
            missing="raise",
        ).fit()
        assert model.converged and np.linalg.matrix_rank(model.model.exog) == len(
            model.params
        )
        return model

    grouped = fit("C(band)")
    expected = (
        pd.read_csv(OUT / "nested_tests.csv").query("subset=='all'").set_index("test")
    )
    for name, small, big in [
        ("groups", fit("1"), grouped),
        ("curvature", fit("z"), fit('cr(z,df=4,constraints="center")')),
    ]:
        lr = 2 * (big.llf - small.llf)
        df = big.df_model - small.df_model
        print(name, lr, df, chi2.sf(lr, df))
        assert df == expected.loc[name, "df"] and np.isclose(
            lr, expected.loc[name, "LR"], atol=0.001, rtol=0
        )
    grads = []
    for band in t.index:
        design = dmatrix(
            "C(language_group)+C(month)+C(band)",
            d.assign(band=pd.Categorical([band] * len(d), categories=t.index)),
            return_type="dataframe",
        )
        assert list(design.columns) == list(grouped.params.index)
        a = design.to_numpy()
        p = expit(a @ grouped.params.to_numpy())
        t.loc[band, "adjusted_pct"] = 100 * np.average(p, weights=d.reviews)
        grads.append(np.average(a * (p * (1 - p))[:, None], axis=0, weights=d.reviews))
    grad = np.array(grads) - grads[0]
    se = 100 * np.sqrt(np.diag(grad @ grouped.cov_params().to_numpy() @ grad.T))
    t["observed_pct"] = 100 * t.positive / t.reviews
    t["gap_pp"] = t.adjusted_pct - t.adjusted_pct.iloc[0]
    t["low_pp"] = t.gap_pp - 1.96 * se
    t["high_pp"] = t.gap_pp + 1.96 * se
    t["active_pct"] = 100 * t.active_critics / t.matched_negative
    t["share_of_active_critics"] = 100 * t.active_critics / t.active_critics.sum()
    print(t.round(2).to_string())
    t.round(5).to_csv(OUT / "portfolio.csv")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
