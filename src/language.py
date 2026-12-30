"""Compare Steam language tags, calendar windows and recorded activity. No ID exports."""

import re
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from patsy import build_design_matrices
from scipy.stats import chi2
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.proportion import confint_proportions_2indep

HERE = Path(__file__).resolve().parent
OUT = HERE / "results"
LAUNCH = int(pd.Timestamp("2024-07-24 06:13:30Z").timestamp())
START = int(pd.Timestamp("2024-08-01T00:00Z").timestamp())
END = int(pd.Timestamp("2026-12-01T00:00Z").timestamp())


def script(body):
    if re.search(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]", body):
        return "han_present"
    if re.search(r"[A-Za-z]", body):
        return "latin_no_han"
    return "other"


def audit(db):
    d = pd.read_sql_query(
        """SELECT app_id,lang,created_utc,updated_utc,body,recommended,
    last_play,recent_min FROM segments WHERE wave='dec26'
    AND lang IN ('english','schinese')""",
        db,
    )
    shared = d[d.created_utc.between(START, END - 1)].copy()
    shared["script"] = shared.body.fillna("").map(script)
    shared["han"] = shared.script.eq("han_present")
    shared.groupby(["app_id", "lang"]).agg(
        n=("lang", "size"),
        positive=("recommended", "sum"),
        han=("han", "sum"),
        rate=("recommended", "mean"),
    ).round(5).to_csv(OUT / "language_aligned.csv")
    a = d[(d.app_id == 1329410) & (d.lang == "english")].copy()
    assert (
        len(a) == 582
        and a[["last_play", "recent_min", "updated_utc"]].notna().all().all()
    )
    a["period"] = np.where(a.created_utc < LAUNCH, "before", "since")
    a["script"] = a.body.fillna("").map(script)
    a["after_launch"] = a.last_play.ge(LAUNCH)
    a["after_august_start"] = a.last_play.ge(START)
    a["recent"] = a.recent_min.gt(0)
    a["updated_before_launch"] = a.updated_utc.lt(LAUNCH)
    # A narrow, post-hoc reading aid. Never classify people or estimate prevalence.
    a["pinyin_candidate"] = a.body.fillna("").str.contains(
        r"(?i)\b(?:(?:sha|bi|youxi|bu|hao|wan){4,}|pianqian|keyi)\b"
    )
    a["english_cue"] = a.script.eq("latin_no_han") & a.body.fillna("").map(
        lambda s: (
            len(
                set(
                    re.findall(
                        r"(?i)\b(?:the|this|that|and|you|they|with|have|for|game|play|are|is|my|to|of|it|in|not|but|can|i)\b",
                        s.lower(),
                    )
                )
            )
            >= 3
        )
    )
    for key, g in [
        ("all", a),
        ("unrevised_prelaunch", a[(a.period == "before") & a.updated_before_launch]),
    ]:
        t = g.groupby(["period", "script"]).agg(
            n=("lang", "size"),
            positive=("recommended", "sum"),
            played_since=("after_launch", "sum"),
            played_aug_on=("after_august_start", "sum"),
            recent=("recent", "sum"),
            english_cues=("english_cue", "sum"),
            cues_played=(
                "english_cue",
                lambda s, g=g: int((s & g.loc[s.index, "after_launch"]).sum()),
            ),
            pinyin_candidates=("pinyin_candidate", "sum"),
        )
        if key == "all":
            assert t.n.sum() == 582
            t.loc["since", ["played_since", "played_aug_on", "cues_played"]] = np.nan
        t.to_csv(OUT / f"language_timeline_{key}.csv")


def contrast(model, target):
    means = []
    gradients = []
    for k in [0, 1]:
        X = np.asarray(
            build_design_matrices(
                [model.model.data.model_spec], target.assign(korean=k)
            )[0]
        )
        p = model.model.predict(model.params, X)
        means.append(p.mean())
        gradients.append((X * (p * (1 - p))[:, None]).mean(axis=0))
    delta = gradients[1] - gradients[0]
    se = np.sqrt(delta @ model.cov_params() @ delta)
    gap = means[1] - means[0]
    return np.array([*means, gap, gap - 1.96 * se, gap + 1.96 * se]) * 100


def behavior(db):
    d = pd.read_sql_query((HERE / "language.sql").read_text(), db)
    assert len(d) == 2000 and d.matched.sum() == 1979
    d["group"] = d.lang.where(
        d.lang.map(d[d.matched == 1].lang.value_counts()).ge(50), "other"
    )
    d.groupby(["group", "negative"]).agg(
        baseline=("lang", "size"),
        matched=("matched", "sum"),
        increase=("increase", "sum"),
        recent=("recent", "sum"),
        changed=("language_changed", "sum"),
    ).to_csv(OUT / "language_activity.csv")
    t = d[d.lang.isin(["english", "koreana"]) & (d.matched == 1)].copy()
    assert len(t) == 1615 and t.prior.ge(0).all()
    t["korean"] = t.lang.eq("koreana").astype(int)
    t["history"] = pd.cut(t.prior, [-1, 0, 599, np.inf], labels=False)
    critics = t[t.negative == 1]
    assert len(critics) == 355
    bands = critics.groupby(["band", "lang"]).agg(
        n=("lang", "size"), added=("increase", "sum"), recent=("recent", "sum")
    )
    assert len(bands) == 10 and bands.n.min() > 0
    bands["weight"] = bands.groupby(level=0).n.transform("sum") / len(critics)
    bands["weighted"] = bands.weight * bands.added / bands.n
    print(bands.groupby(level=1).weighted.sum())
    bands.to_csv(OUT / "language_bands.csv")
    results = []
    for y in ["increase", "recent"]:
        a, b = [critics.loc[critics.korean == k, y] for k in [1, 0]]
        lo, hi = confint_proportions_2indep(
            a.sum(), len(a), b.sum(), len(b), method="newcomb", compare="diff"
        )
        for spec, control in [
            ("raw", ""),
            ("adjusted", " + C(band) + C(month)"),
            ("history", " + C(band) + C(month) + C(history)"),
        ]:
            fits = []
            for op in ["+", "*"]:
                fit = smf.glm(
                    f"{y} ~ korean {op} negative" + control,
                    t,
                    family=sm.families.Binomial(),
                    missing="raise",
                ).fit()
                assert fit.converged and np.linalg.matrix_rank(fit.model.exog) == len(
                    fit.params
                )
                fits.append(fit)
            lr = 2 * (fits[1].llf - fits[0].llf)
            estimates = contrast(fits[1], critics)
            if spec == "raw":
                np.testing.assert_allclose(
                    estimates[:2], [100 * b.mean(), 100 * a.mean()]
                )
                estimates[3:] = [100 * lo, 100 * hi]
            results.append(
                [y, spec, *estimates, lr, chi2.sf(lr, 1), max(abs(fits[1].params))]
            )
    r = pd.DataFrame(
        results,
        columns=[
            "outcome",
            "spec",
            "english_pct",
            "korean_pct",
            "gap_pp",
            "low_pp",
            "high_pp",
            "interaction_lr",
            "interaction_p",
            "max_abs_coef",
        ],
    )
    r["holm_two"] = r.groupby("spec").interaction_p.transform(
        lambda s: multipletests(s, method="holm")[1]
    )
    r["holm_all"] = multipletests(r.interaction_p, method="holm")[1]
    r.round(6).to_csv(OUT / "language_models.csv", index=False)


if __name__ == "__main__":
    with closing(
        sqlite3.connect(
            (Path(sys.argv[1]) / "analysis.sqlite").resolve().as_uri() + "?mode=ro",
            uri=True,
        )
    ) as db:
        audit(db)
        behavior(db)
