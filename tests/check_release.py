"""Cross-check outputs against source pages and the private warehouse."""

import json
import sqlite3
import sys
from pathlib import Path

import pandas as pd

out = Path(__file__).resolve().parent / "results"
base = Path(sys.argv[1])
db = sqlite3.connect(
    (base / "analysis.sqlite").resolve().as_uri() + "?mode=ro", uri=True
)
assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
assert not db.execute("PRAGMA foreign_key_check").fetchall()
for app in [1329410, 2739990]:
    votes = {}
    for p in sorted((base / "dec" / str(app)).glob("*.json")):
        for r in json.loads(p.read_text())["response"].get("reviews", []):
            votes.setdefault(int(r["recommendationid"]), int(r["voted_up"]))
    actual = dict(
        db.execute(
            "SELECT review_id,recommended FROM observation WHERE app_id=? AND wave='dec26'",
            (app,),
        )
    )
    assert votes == actual
    print("Matched API keys and votes", app, len(votes), sum(votes.values()))
    for name in ["annual", "languages"]:
        d = pd.read_csv(out / (name + ".csv"))
        g = d[d.app_id == app]
        assert g["size"].sum() == len(votes) and g["sum"].sum() == sum(votes.values())
old = pd.read_csv(base / "mahjong_soul_steam_reviews_2000.csv")
now = pd.read_sql_query(
    "SELECT review_id,total_min FROM observation WHERE app_id=2739990 AND wave='dec26'",
    db,
)
p = old.merge(now, on="review_id", how="left", validate="one_to_one")
p["delta"] = p.total_min - p.total_playtime_minutes
for _, r in pd.read_csv(out / "followup_summary.csv").iterrows():
    q = p[p.recommended == bool(r.baseline_vote)]
    assert (
        len(q) == r.original_n
        and q.delta.notna().sum() == r.matched
        and (q.delta > 0).sum() == r.increased
    )
print("Independent pandas follow-up reconciled")
print(
    "Distinct reviews, observations",
    *[
        db.execute("SELECT COUNT(*) FROM " + t).fetchone()[0]
        for t in ["review", "observation"]
    ],
)
assert (
    db.execute("SELECT COUNT(*) FROM annotation WHERE reviewer='assistant'").fetchone()[
        0
    ]
    == 100
)
assert not set(pd.read_csv(base / "pilot_mapping.csv").review_id) & set(
    pd.read_csv(base / "holdout_mapping.csv").review_id
)
assert pd.read_csv(base / "holdout.csv").label.isna().all()
print("Disjoint samples, pending human annotation at release")
print("Counts of total below at-review by edition and month")
print(
    db.execute(
        "SELECT app_id,strftime('%Y-%m',created_utc,'unixepoch'),count(*) FROM segments WHERE total_min<at_min GROUP BY 1,2"
    ).fetchall()
)
