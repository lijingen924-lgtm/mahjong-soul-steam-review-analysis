"""Reproduce the five original scripts offline without touching their outputs."""

import contextlib
import hashlib
import os
import runpy
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy.stats import chi2, fisher_exact
from statsmodels.stats.multitest import multipletests

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "stage/results"
FILE = "mahjong_soul_steam_reviews_2000.csv"


def audit(data):
    raw = pd.read_csv(data / FILE)
    sample = pd.read_csv(data / FILE.replace("2000", "sample"))
    diff = [k for k in sample if not sample[k].equals(raw[k])]
    print(
        "Sample rows, shared IDs, differing columns",
        len(sample),
        len(set(sample.review_id) & set(raw.review_id)),
        diff,
    )
    print("Frozen input SHA256", hashlib.sha256((data / FILE).read_bytes()).hexdigest())
    assert len(raw) == raw.review_id.nunique() == 2000
    assert (
        raw.recommended.sum() == 1539
        and raw.steam_purchase.all()
        and not raw.received_for_free.any()
    )
    # Reconstruct only the API keys preserved in the CSV. HTTP itself is not replayed.
    rows = [
        dict(
            recommendationid=x.review_id,
            language=x.language,
            review=x.review_text,
            voted_up=x.recommended,
            timestamp_created=x.timestamp_created,
            votes_up=x.helpful_votes,
            votes_funny=x.funny_votes,
            comment_count=x.comment_count,
            steam_purchase=x.steam_purchase,
            received_for_free=x.received_for_free,
            author=dict(
                playtime_at_review=x.playtime_at_review_minutes,
                playtime_forever=x.total_playtime_minutes,
            ),
        )
        for x in raw.itertuples()
    ]
    wd = Path.cwd()
    with tempfile.TemporaryDirectory() as td:
        try:
            os.chdir(td)
            with open(os.devnull, "w") as null, contextlib.redirect_stdout(null):
                with patch("requests.get") as get, patch("time.sleep"):
                    get.return_value.json.side_effect = [
                        {"reviews": rows[i : i + 100], "cursor": str(i)}
                        for i in range(0, 2000, 100)
                    ]
                    runpy.run_path(str(ROOT / "Steam_reviews_global.py"))
                pd.testing.assert_frame_equal(pd.read_csv(FILE), raw)
                for name in (
                    "logistic_analysis",
                    "playtime_group_analysis",
                    "playtime_language_analysis",
                    "review_topic_analysis",
                ):
                    with patch.object(sys, "argv", [name, FILE]):
                        result = runpy.run_path(str(ROOT / (name + ".py")))
            for f in sorted(ROOT.glob("*.csv")):
                a, b = pd.read_csv(f), pd.read_csv(f.name)
                pd.testing.assert_frame_equal(a, b, rtol=1e-10, atol=1e-10)
                print("PASS", f.name, len(a))
        finally:
            os.chdir(wd)
    neg = result["negative_reviews"]
    x = []
    for subset, frame in [
        ("pooled", neg),
        ("no_meme", neg[~neg.meme_or_copypasta]),
    ] + list(neg.groupby("language")):
        for tag in result["TOPIC_PATTERNS"]:
            g = frame.playtime_at_review_minutes >= 12000
            n, m = int(g.sum()), int((~g).sum())
            a, b = int(frame.loc[g, tag].sum()), int(frame.loc[~g, tag].sum())
            odds, p = fisher_exact([[a, n - a], [b, m - b]], alternative="two-sided")
            x.append([subset, tag, a, n, b, m, 100 * (a / n - b / m), odds, p])
    tests = pd.DataFrame(
        x, columns="subset topic high_hits high_n low_hits low_n gap_pp OR p".split()
    )
    tests["holm_within_five"] = tests.groupby("subset").p.transform(
        lambda p: multipletests(p, method="holm")[1]
    )
    tests.to_csv(OUT / "fisher.csv", index=False)
    print(tests.iloc[:5].to_string(index=False))
    d = raw.assign(
        y=raw.recommended.astype(int), z=np.log1p(raw.playtime_at_review_hours)
    )
    d["lang"] = d.language.where(
        d.language.map(d.language.value_counts()) >= 50, "other"
    )
    print(
        "Heatmap cells eligible",
        sum(pd.read_csv(ROOT / "playtime_language_analysis.csv").review_count >= 20),
    )
    results = []
    for label, t in [
        ("all", d),
        (
            "interior_months",
            d[~d.review_month.isin([d.review_month.min(), d.review_month.max()])],
        ),
        ("exclude_top_1pct", d[d.z <= d.z.quantile(0.99)]),
    ]:

        def fit(term, t=t):
            mod = smf.glm(
                "y ~ C(lang)+C(review_month)+" + term,
                t,
                family=sm.families.Binomial(),
                missing="raise",
            ).fit()
            assert mod.converged and mod.nobs == len(t)
            return mod

        for test, small, big in [
            ("groups", "1", "C(playtime_group)"),
            ("curvature", "z", 'cr(z,df=4,constraints="center")'),
        ]:
            a, b = fit(small), fit(big)
            lr = 2 * (b.llf - a.llf)
            df = b.df_model - a.df_model
            results.append([label, len(t), test, lr, df, chi2.sf(lr, df)])
    res = pd.DataFrame(results, columns="subset n test LR df p".split())
    res.to_csv(OUT / "nested_tests.csv", index=False)
    print(res.to_string(index=False))


if __name__ == "__main__":
    audit(Path(sys.argv[1]).resolve())
