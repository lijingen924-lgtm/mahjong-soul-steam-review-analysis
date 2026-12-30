"""Evaluate the locked rules on human labels 201-400. Never export review bodies."""

import hashlib
import json
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

import numpy as np
import pandas as pd
from statsmodels.stats.proportion import proportion_confint

from annotate import frame, score
from diagnose_v2 import OUT, ROOT, sha
from fairness_v2 import detect, normalize
from validate_human import metrics

LABEL_SHA = "e906810a4db2ef72c8d3d0cb0ad6680c16f0ba101bae9c450ef0cf2d7953f286"
SCREENS = ["v1", "strict", "broad"]


def load(base):
    m = json.loads((OUT / "v2_manifest.json").read_text())
    ids = base / "v2_reserved_ids.txt"
    packet = base / "v2_blind_201_400.json"
    for f, key in [
        (ROOT / "annotate.py", "prior_screen_sha256"),
        (ROOT / "fairness_v2.py", "screen_sha256"),
        (ids, "reserved_id_sha256"),
        (packet, "blind_sha256"),
    ]:
        assert sha(f) == m[key]
    labels = []
    for start in range(201, 401, 10):
        batch = json.loads((base / f"v2_human_{start}_{start + 9}.json").read_text())
        assert batch["reviewer"] == "human" and all(
            batch[k] == m[k] for k in ["screen_sha256", "blind_sha256"]
        )
        assert len(batch["labels"]) == 10
        labels.extend(batch["labels"][str(i)] for i in range(start, start + 10))
    assert hashlib.sha256("".join(labels).encode()).hexdigest() == LABEL_SHA
    with closing(
        sqlite3.connect(
            (base / "analysis.sqlite").resolve().as_uri() + "?mode=ro", uri=True
        )
    ) as db:
        full = frame(db)
    full["key"] = full.body.map(normalize)
    prior = pd.concat(
        [pd.read_csv(base / f"{name}_mapping.csv") for name in ["pilot", "holdout"]]
    )
    seen = full.merge(prior, on="review_id", validate="one_to_one")
    assert len(seen) == m["prior_sample_rows"] and len(full) == m["n"]
    pool = full[~full.key.isin(seen.key)].sort_values("review_id")
    assert len(pool) == m["eligible"]
    d = pool.sample(n=m["reserved"], random_state=m["seed"]).reset_index(drop=True)
    assert list(map(str, d.review_id)) == ids.read_text().splitlines()
    assert d.key.nunique() == m["reserved_unique_texts"] and d.review_id.is_unique
    d["item"] = range(201, 401)
    assert d[["item", "body"]].to_dict("records") == json.loads(packet.read_text())
    d["label"] = [{"Y": "yes", "N": "no", "U": "uncertain"}[x] for x in labels]
    d["v1"] = d.flag
    signals = d.body.map(detect)
    d["strict"] = signals.map(lambda x: x.tier == "strict")
    d["broad"] = signals.map(lambda x: x.tier != "none")
    d["reason"] = signals.map(lambda x: ",".join(x.cues + x.exclusions))
    return d


def evaluate(g, rule, include_f1_ci=True):
    cases = g[g.label != "uncertain"].copy()
    cases["hit"] = cases[rule]
    r = metrics(cases)
    check = score(cases.assign(flag=cases.hit))
    assert all(r[k] == check[k] for k in ["tp", "fp", "fn", "tn"])
    tp, fp, fn, tn = [r[k] for k in ["tp", "fp", "fn", "tn"]]
    for key, num, n in [
        ("precision", tp, tp + fp),
        ("recall", tp, tp + fn),
        ("accuracy", tp + tn, len(cases)),
        ("specificity", tn, tn + fp),
    ]:
        if n:
            r[key + "_lo"], r[key + "_hi"] = proportion_confint(num, n, method="wilson")
    if include_f1_ci and tp and fp + fn:
        # Conditional on clear rows, resample confusion cells at the review level.
        a, b, c, _ = (
            np.random.default_rng(20261229)
            .multinomial(len(cases), np.array([tp, fp, fn, tn]) / len(cases), 20000)
            .T
        )
        denom = 2 * a + b + c
        r["f1_lo"], r["f1_hi"] = np.percentile(
            2 * a[denom > 0] / denom[denom > 0], [2.5, 97.5]
        )
    return dict(
        screen=rule,
        total=len(g),
        uncertain=int((g.label == "uncertain").sum()),
        uncertain_hits=int(g.loc[g.label == "uncertain", rule].sum()),
        **r,
    )


def run(base):
    d = load(base)
    groups = {"clear": d, "unique_first": d.drop_duplicates("key")}
    for label in ["yes", "no"]:
        groups["uncertain_as_" + label] = d.assign(
            label=d.label.replace("uncertain", label)
        )
    groups.update(dict(tuple(d.groupby("band"))))
    rows = [
        dict(
            scenario=name,
            **evaluate(
                g,
                k,
                name
                in ["clear", "unique_first", "uncertain_as_yes", "uncertain_as_no"],
            ),
        )
        for name, g in groups.items()
        for k in SCREENS
    ]
    pd.DataFrame(rows).round(6).to_csv(OUT / "validation_v2_metrics.csv", index=False)
    clear = d[d.label != "uncertain"]
    errors = {
        k: {
            name: clear.loc[(clear.label == label) & (clear[k] == hit), "item"].tolist()
            for name, label, hit in [
                ("fp", "no", True),
                ("fn", "yes", False),
                ("tp", "yes", True),
            ]
        }
        for k in SCREENS
    }
    errors["counts"] = d.label.value_counts().to_dict()
    errors["duplicate_label_conflicts"] = int(
        (d.groupby("key").label.nunique() > 1).sum()
    )
    (OUT / "holdout_items.json").write_text(json.dumps(errors, indent=2) + "\n")
    order = d.assign(half=np.where(d.item <= 300, "201-300", "301-400")).groupby("half")
    print(order.label.value_counts(), order.broad.sum())
    print(errors)
    print(
        d.loc[
            d.broad | d.v1, ["item", "label", "v1", "strict", "broad", "reason"]
        ].to_string(index=False)
    )


if __name__ == "__main__":
    run(Path(sys.argv[1]))
