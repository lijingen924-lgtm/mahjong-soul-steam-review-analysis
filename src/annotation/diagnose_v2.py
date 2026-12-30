"""Run descriptive diagnostics, never fit rules on the new validation sample."""

import hashlib
import json
import sqlite3
import sys
from pathlib import Path

import pandas as pd

from annotate import frame
from fairness_v2 import detect, normalize
from validate_human import RULE_SHA, metrics

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "results"


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def run(base):
    manifest = OUT / "v2_manifest.json"
    frozen = json.loads(manifest.read_text()) if manifest.exists() else None
    if frozen and frozen["screen_sha256"] != sha(ROOT / "fairness_v2.py"):
        raise ValueError("Frozen V2 changed. Version the new screen separately.")
    assert sha(ROOT / "annotate.py") == RULE_SHA
    db = sqlite3.connect(
        (base / "analysis.sqlite").resolve().as_uri() + "?mode=ro", uri=True
    )
    full = frame(db)
    labels = pd.read_sql_query(
        """SELECT review_id,label,reviewer FROM annotation
      WHERE app_id=1329410 AND wave='dec26' AND rubric='v2'""",
        db,
    )
    db.close()
    assert (
        len(full) == 10210
        and full.review_id.is_unique
        and labels.review_id.nunique() == len(labels) == 200
    )
    assert labels.reviewer.value_counts().to_dict() == {"human": 100, "assistant": 100}
    full["key"] = full.body.map(normalize)
    signals = full.body.map(detect)
    full["tier"] = signals.map(lambda result: result.tier)
    full["streak_only"] = signals.map(
        lambda result: result.tier == "review" and result.cues == ("streak",)
    )
    full["strict"] = full.tier == "strict"
    full["broad"] = full.tier != "none"
    counts = full.groupby("band")[["flag", "strict", "broad", "streak_only"]].sum()
    counts["reviews"] = full.groupby("band").size()
    counts["broad_without_streak_only"] = counts.broad - counts.streak_only
    counts.to_csv(OUT / "v2_sensitivity.csv")
    dev = full.merge(labels, on="review_id", validate="one_to_one")
    assert len(dev) == 200
    dev = dev.merge(
        pd.concat(
            [pd.read_csv(base / (n + "_mapping.csv")) for n in ["pilot", "holdout"]]
        ),
        on="review_id",
        validate="one_to_one",
    )
    assert len(dev) == 200 and dev.item.is_unique
    assert all(
        hashlib.sha256(x.body.encode()).hexdigest() == x.body_hash
        for x in dev.itertuples()
    )
    stats = []
    for reviewer, g in dev.groupby("reviewer"):
        for name, hits in [
            ("frozen", g.flag),
            ("strict", g.tier == "strict"),
            ("broad", g.tier != "none"),
        ]:
            a = g.assign(hit=hits)
            stats.append(
                dict(
                    reviewer=reviewer,
                    screen=name,
                    uncertain_hits=int(a.loc[a.label == "uncertain", "hit"].sum()),
                    **metrics(a[a.label != "uncertain"]),
                )
            )
    s = pd.DataFrame(stats)
    print(s.round(3).to_string(index=False))
    s.to_csv(OUT / "v2_development.csv", index=False)
    h = dev[dev.reviewer == "human"]
    print(h.groupby(["tier", "label"]).item.apply(list))
    positives = h[h.label == "yes"]
    bands = positives.groupby("band")[["flag", "strict", "broad"]].sum()
    bands["human_yes"] = positives.groupby("band").size()
    bands.to_csv(OUT / "v2_positive_hits.csv")
    assert s.loc[(s.reviewer == "human") & (s.screen == "frozen")].iloc[0][
        ["tp", "fp", "fn", "tn"]
    ].tolist() == [5, 0, 15, 58]
    pd.crosstab(full.band, full.tier, margins=True).to_csv(OUT / "v2_retrieval.csv")
    # Prospective review-level draw. Exclude all text seen in the two previous samples.
    eligible = full[~full.key.isin(dev.key)].sort_values("review_id")
    prospective = eligible.sample(n=200, random_state=20261229)
    assert not set(prospective.key) & set(dev.key)
    assert not set(prospective.review_id) & set(dev.review_id)
    ids = "\n".join(map(str, prospective.review_id)) + "\n"
    lock = base / "v2_reserved_ids.txt"
    if lock.exists():
        assert lock.read_text() == ids
    else:
        with lock.open("x") as f:
            f.write(ids)
    blind = (
        json.dumps(
            [{"item": i, "body": body} for i, body in enumerate(prospective.body, 201)],
            ensure_ascii=False,
            indent=2,
        )
        + "\n"
    )
    packet = base / "v2_blind_201_400.json"
    if packet.exists():
        assert packet.read_text() == blind
    else:
        with packet.open("x") as f:
            f.write(blind)
    meta = {
        "blind_sha256": sha(packet),
        "reserved_unique_texts": int(prospective.key.nunique()),
        "screen_sha256": sha(ROOT / "fairness_v2.py"),
        "prior_screen_sha256": RULE_SHA,
        "n": len(full),
        "prior_sample_rows": len(dev),
        "eligible": len(eligible),
        "reserved": len(prospective),
        "reserved_id_sha256": sha(lock),
        "seed": 20261229,
    }
    if frozen is None:
        manifest.write_text(json.dumps(meta, indent=2) + "\n")
    elif frozen != meta:
        raise ValueError("Sample differs from frozen V2 manifest")
    print(meta)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
