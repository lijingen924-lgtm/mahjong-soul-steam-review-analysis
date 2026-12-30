"""Post-hoc cue exploration. This is not a validation of a new classifier."""

import sqlite3
import sys
from contextlib import closing
from pathlib import Path

import pandas as pd

from annotate import frame
from evaluate_holdout import OUT, load
from fairness_v2 import normalize


def masks(body):
    x = body.map(normalize)
    pay = x.str.contains("充钱|冲钱|氪|充值|充完|充了|充1000|月卡")
    outcome = x.str.contains(
        "胜率|赢|输|胡|好牌|牌运|发牌|点炮|自摸|垫底|连败|连胜|和牌"
    )
    deal = x.str.contains("发牌|牌山|摸牌|配牌")
    play = x.str.contains("立直|点炮|放铳")
    any_cue = (pay & outcome) | deal | play
    return {
        "short": x.str.len() <= 10,
        "middle": x.str.len().between(11, 30),
        "long": x.str.len() > 30,
        "pay": pay,
        "pay_outcome": pay & outcome,
        "pay_no_outcome": pay & ~outcome,
        "deal": deal,
        "play": play,
        "streak": x.str.contains("恶调"),
        "any_cue": any_cue,
        "no_cue": ~any_cue,
    }


def run(base):
    with closing(
        sqlite3.connect(
            (base / "analysis.sqlite").resolve().as_uri() + "?mode=ro", uri=True
        )
    ) as c:
        full = frame(c)
        labels = pd.read_sql_query(
            """SELECT review_id,label FROM annotation WHERE app_id=1329410
        AND reviewer='human' AND rubric='v2' AND wave='dec26'""",
            c,
        )
    dev = labels.merge(full, on="review_id", validate="one_to_one")
    test = load(base)
    assert len(dev) == 100 and len(test) == 200 and len(full) == 10210
    rows = []
    for name, d in [("development", dev), ("used_holdout", test), ("frame", full)]:
        flags = masks(d.body)
        assert (
            (flags["short"].astype(int) + flags["middle"] + flags["long"]).eq(1).all()
        )
        for key, mask in flags.items():
            counts = (
                d.loc[mask, "label"]
                .value_counts()
                .reindex(["yes", "no", "uncertain"], fill_value=0)
                .tolist()
                if "label" in d
                else [None] * 3
            )
            rows.append([name, key, int(mask.sum()), *counts])
    t = pd.DataFrame(rows, columns=["sample", "cue", "n", "yes", "no", "uncertain"])
    t.to_csv(OUT / "cue_exploration.csv", index=False, float_format="%.0f")
    print(t[t.cue.isin(["any_cue", "no_cue"])])


if __name__ == "__main__":
    run(Path(sys.argv[1]))
