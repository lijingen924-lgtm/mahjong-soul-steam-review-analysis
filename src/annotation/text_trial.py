"""Bounded internal trial. No deployment, model export or holdout claims."""

import sqlite3
import sys
from contextlib import closing
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import expit

from annotate import frame
from cue_exploration import masks
from evaluate_holdout import OUT, load
from fairness_v2 import normalize
from validate_human import metrics


def data(base):
    with closing(
        sqlite3.connect(
            (base / "analysis.sqlite").resolve().as_uri() + "?mode=ro", uri=True
        )
    ) as db:
        dev = pd.read_sql_query(
            """select review_id,label from annotation where reviewer='human' and rubric='v2' and app_id=1329410 and wave='dec26' order by review_id""",
            db,
        ).merge(frame(db), validate="one_to_one")
    test = load(base)
    dev["v1"] = dev.flag
    from fairness_v2 import detect

    dev["broad"] = dev.body.map(lambda text: detect(text).tier != "none")
    assert len(dev) == 100 and len(test) == 200
    return pd.concat(
        [dev.assign(batch="first100"), test.assign(batch="next200")], ignore_index=True
    )


def features(body):
    x = body.map(normalize)
    f = masks(body)
    return np.column_stack(
        [
            np.log1p(x.str.len()),
            f["pay"],
            f["pay_outcome"],
            f["deal"],
            f["play"],
            f["streak"],
            x.str.contains("系统|算法|机制|做局|控牌|胜率|安排|针对|暗调"),
            x.str.contains("总是|把把|一直|每次|天天|永远|连续|连着|必"),
            x.str.contains("不信|没|不是|不可能"),
            x.str.contains("[?吗吧]"),
        ]
    ).astype(float)


def predict(train, y, test):
    # Standardize log length only. L2 penalty on slopes, unpenalized intercept.
    mean = train[:, 0].mean()
    sd = train[:, 0].std() or 1

    def design(x):
        return np.column_stack([np.ones(len(x)), (x[:, 0] - mean) / sd, x[:, 1:]])

    a = design(train)

    def loss(w):
        z = a @ w
        return np.sum(np.logaddexp(0, z) - y * z) + 0.5 * (w[1:] @ w[1:]), a.T @ (
            expit(z) - y
        ) + np.r_[0, w[1:]]

    fit = minimize(loss, np.zeros(a.shape[1]), jac=True, method="L-BFGS-B")
    assert fit.success
    return expit(design(test) @ fit.x)


def folds(d, seed):
    rng = np.random.default_rng(seed)
    groups = d.groupby("key").agg(batch=("batch", "first"), label=("label", "first"))
    mapping = {}
    for _, g in groups.groupby(["batch", "label"]):
        for i, k in enumerate(rng.permutation(g.index)):
            mapping[k] = i % 5
    return d.key.map(mapping).to_numpy()


def run(base):
    original = data(base)
    original["key"] = original.body.map(normalize)
    original["combined"] = masks(original.body)["any_cue"]
    assert original.groupby("key").batch.nunique().max() == 1
    rows = []

    def record(d, mode, model, hit, seed):
        for b, t in d.assign(hit=hit).groupby("batch"):
            rows.append(dict(mode=mode, model=model, seed=seed, batch=b, **metrics(t)))

    for mode in ["clear", "U_no", "U_yes", "recheck"]:
        d = original.copy()
        if mode == "recheck":
            changes = (
                pd.read_csv(OUT / "adjudication_16.csv")
                .set_index("item")
                .clarified.map({"Y": "yes", "N": "no", "U": "uncertain"})
            )
            d.label = d.item.map(changes).fillna(d.label)
        if mode.startswith("U_"):
            d.label = d.label.replace("uncertain", mode[2:])
        d = d[d.label != "uncertain"].reset_index(drop=True)
        x = features(d.body)
        y = d.label.eq("yes").astype(int).to_numpy()
        for model in ["v1", "broad", "combined"]:
            record(d, mode, model, d[model], 0)
        for seed in range(10):
            fold = folds(d, seed)
            prob = np.full(len(d), np.nan)
            for i in range(5):
                m = fold == i
                assert not set(d.key[m]) & set(d.key[~m])
                prob[m] = predict(x[~m], y[~m], x[m])
            assert np.isfinite(prob).all()
            record(d, mode, "ridge", prob >= 0.5, seed)
        split = d.batch.eq("next200").to_numpy()
        cross = np.empty(len(d))
        for m in [split, ~split]:
            cross[m] = predict(x[~m], y[~m], x[m])
        record(d, mode, "other_batch_train", cross >= 0.5, 0)
    r = pd.DataFrame(rows)
    r.round(6).to_csv(OUT / "text_trial.csv", index=False)
    print(
        r.groupby(["mode", "batch", "model"])[["precision", "recall", "f1"]]
        .mean()
        .round(3)
        .to_string()
    )


if __name__ == "__main__":
    run(Path(sys.argv[1]))
