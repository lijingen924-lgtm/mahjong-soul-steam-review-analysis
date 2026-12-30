"""Cross-check the three playtime measures against frozen source files."""

import ast
import json
import re
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

import pandas as pd
from scipy.stats import fisher_exact

HERE = Path(__file__).resolve().parent
OUT = HERE / "results"


def verify(base):
    raw = pd.read_csv(base / "mahjong_soul_steam_reviews_2000.csv")
    assert len(raw) == 2000 and raw.review_id.is_unique
    dec = {}
    for file in sorted((base / "dec/2739990").glob("*.json")):
        for r in json.loads(file.read_text())["response"].get("reviews", []):
            a = r["author"]
            key = int(r["recommendationid"])
            assert key not in dec
            dec[key] = (
                a["playtime_forever"],
                a["playtime_at_review"],
                a["playtime_last_two_weeks"],
                int(r["voted_up"]),
            )
    assert len(dec) == 4607
    with closing(
        sqlite3.connect(
            (base / "analysis.sqlite").resolve().as_uri() + "?mode=ro", uri=True
        )
    ) as db:
        rows = pd.read_sql_query(
            (HERE / "interval_audit.sql").read_text(), db
        ).set_index("review_id")
    assert rows.index.is_unique and set(rows.index) == set(raw.review_id)
    for r in raw.itertuples():
        x = rows.loc[r.review_id]
        start = r.playtime_at_review_minutes
        sep = r.total_playtime_minutes
        assert x.vote == int(r.recommended) and x.prior == sep - start >= 0
        if r.review_id not in dec:
            assert x.iloc[2:].isna().all()
            continue
        end, updated, recent, later = dec[r.review_id]
        assert tuple(x.iloc[2:]) == (
            end - sep,
            end - start,
            end - updated,
            recent,
            later,
            int(updated != start),
        )
        assert (
            x.prior + x.follow == x.cumulative
            and x.follow >= recent >= 0
            and x.revised >= 0
        )
    prior = pd.read_csv(OUT / "activity_prior_band.csv")
    summary = []
    for vote, g in rows.groupby("vote"):
        p = prior[prior.baseline_vote == vote]
        m = g.dropna()
        assert len(m) == p.matched.sum()
        early = m.prior.gt(0)
        late = m.follow.gt(0)
        cells = [
            int(((early == a) & (late == b)).sum())
            for a in (False, True)
            for b in (False, True)
        ]
        zero = p.loc[p.prior_band == "A zero"].iloc[0]
        assert cells[0] == zero.matched - zero.increased and cells[1] == zero.increased
        assert (
            sum(cells[1:])
            == len(m) - zero.matched + zero.increased
            == m.cumulative.gt(0).sum()
        )
        assert (
            late.sum() == p.increased.sum()
            and m.recent.gt(0).sum() == p.recent_active.sum()
        )
        summary.append(
            [
                vote,
                len(g),
                len(m),
                *cells,
                int(m.cumulative.gt(0).sum()),
                int(late.sum()),
                int(m.recent.gt(0).sum()),
                int(m.shifted.sum()),
                int(m.revised.gt(0).sum()),
                int((late & m.later_vote.eq(0)).sum()),
            ]
        )
    table = pd.DataFrame(
        summary,
        columns=["vote", "baseline", "matched", "neither", "follow_only", "prior_only", "both", "cumulative", "follow", "recent", "shifted", "revised", "negative_at_end_of_follow_active"],
    )
    assert table.iloc[:, :12].values.tolist() == [
        [0, 461, 453, 105, 11, 139, 198, 348, 209, 101, 22, 346],
        [1, 1539, 1526, 99, 25, 505, 897, 1427, 922, 458, 29, 1424],
    ]
    assert table.iloc[0, -1] == 203
    table.to_csv(OUT / "interval_audit.csv", index=False)
    print(table.to_string(index=False))
    dictionary(raw)


def dictionary(raw):
    tree = ast.parse((HERE.parent / "review_topic_analysis.py").read_text())
    patterns = ast.literal_eval(
        next(
            n.value
            for n in tree.body
            if isinstance(n, ast.Assign) and n.targets[0].id == "TOPIC_PATTERNS"
        )
    )
    old = patterns["Frustration / burnout"]
    cheating = patterns["Cheating / competitive integrity"]
    for s in ["접속이 안 돼요", "직접 해보세요", "욕심"]:
        assert re.search(old, s)
    assert re.search(cheating, "게임의 핵심")
    for s in ["so frustrating", "this game sucks", "full of cheaters"]:
        assert not any(re.search(p, s) for p in patterns.values())
    reduced = old.replace("|접", r"|(?<!직)접(?!속)")
    expanded = reduced.replace(
        "frustrat|", r"frustrat(?:e|es|ed|ing|ion|ions)|"
    ).replace("suck|", r"suck(?:s|ed|ing)?|")
    d = raw[~raw.recommended & raw.language.isin(["english", "koreana"])]
    text = (
        d.review_text.fillna("")
        .str.lower()
        .str.replace(r"\s+", " ", regex=True)
        .str.strip()
    )
    high = d.playtime_at_review_minutes.ge(12000)
    assert high.sum() == 54 and (~high).sum() == 308
    results = []
    for name, pattern in [
        ("legacy", old),
        ("two_korean_exclusions", reduced),
        ("plus_english_forms", expanded),
    ]:
        hit = text.str.contains(pattern)
        a, b = int(hit[high].sum()), int(hit[~high].sum())
        results.append(
            [name, a, b, fisher_exact([[a, 54 - a], [b, 308 - b]]).statistic]
        )
    assert [r[1:3] for r in results] == [[33, 63], [33, 60], [33, 65]]
    pd.DataFrame(
        results,
        columns=[
            "diagnostic_only",
            "hits_200plus_of_54",
            "hits_under200_of_308",
            "hit_odds_ratio",
        ],
    ).to_csv(OUT / "legacy_diagnostics.csv", index=False)
    print("Legacy diagnostic only. Seven counterexamples reproduced.")


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
