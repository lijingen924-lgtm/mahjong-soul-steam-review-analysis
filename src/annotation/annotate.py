"""Keep review text private. Sampling is blind to vote, hours and detector prediction."""

import csv
import hashlib
import json
import re
import sqlite3
import sys
from pathlib import Path

import pandas as pd
from statsmodels.stats.proportion import proportion_confint

HERE = Path(__file__).resolve().parent
RULE = r"控牌|控[制]?胜率|搞牌|操[纵控]|暗改|做牌|做局|发牌[机员]|牌山.{0,8}(?:问题|假|有毒|恶心|不正常|针对|不公)|系统.{0,8}(?:针对|安排|制裁|调控)|不公平|不公正|杀熟|脚本发牌|牌谱造假|氪金.{0,6}(?:赢|好牌)|黑箱"


def flag(text):
    return bool(re.search(RULE, text))


def frame(c):
    d = pd.read_sql_query(
        """SELECT review_id,body,band,recommended FROM segments WHERE wave='dec26'
    AND app_id=1329410 AND lang='schinese' AND created_utc>=1735689600 AND created_utc<1767225600
    ORDER BY review_id""",
        c,
    )
    d = d[d.body.fillna("").str.strip().ne("")].copy()
    d["flag"] = d.body.map(flag)
    return d


def score(a):
    z = a[a.label != "uncertain"]
    y = z.label == "yes"
    pred = z.flag
    tp = int((pred & y).sum())
    result = dict(
        n=len(a),
        uncertain=len(a) - len(z),
        tp=tp,
        fp=int((pred & ~y).sum()),
        fn=int((~pred & y).sum()),
        tn=int((~pred & ~y).sum()),
    )
    for k, n in [("precision", int(pred.sum())), ("recall", int(y.sum()))]:
        result[k] = tp / n if n else None
        result[k + "_wilson95"] = (
            list(proportion_confint(tp, n, method="wilson")) if n else None
        )
    return result


def run(base, labels=None):
    c = sqlite3.connect(base / "analysis.sqlite")
    d = frame(c)
    print("eligible", len(d), "flagged", d.flag.sum())
    a = d.sample(n=200, random_state=20261228).reset_index(drop=True)
    a["item"] = range(1, len(a) + 1)
    a["label"] = ""
    a["body_hash"] = a.body.map(lambda t: hashlib.sha256(t.encode()).hexdigest())
    for key, b in [("pilot", a.iloc[:100]), ("holdout", a.iloc[100:])]:
        file = base / (key + ".csv")
        if not file.exists():
            b[["item", "body", "label"]].assign(body=lambda t: "'" + t.body).to_csv(
                file, index=False, encoding="utf-8-sig", quoting=csv.QUOTE_ALL
            )
        (base / (key + "_mapping.csv")).write_text(
            b[["item", "review_id", "body_hash"]].to_csv(index=False)
        )
    if labels:
        gold = pd.read_csv(labels)
        assert gold.item.is_unique and set(gold.label) <= set(
            ["yes", "no", "uncertain"]
        )
        b = a.drop(columns="label").merge(gold, on="item", validate="one_to_one")
        assert len(b) == len(gold) == 100
        if "digest" in gold:
            assert (b.body_hash == b.digest).all()
            assert b.item.max() == 100
            source = "assistant"
        else:
            assert b.item.min() == 101 and (b.body_y == "'" + b.body_x).all()
            source = "human"
        c.execute("pragma foreign_keys=on")
        c.executemany(
            "INSERT OR REPLACE INTO annotation VALUES(1329410,?,'dec26',?,'v1',?)",
            [(int(x.review_id), source, x.label) for x in b.itertuples()],
        )
        c.commit()
        result = score(b)
        print(result)
        (HERE / "results" / (source + "_screen.json")).write_text(
            json.dumps(result, indent=2)
        )
        d.groupby("band").flag.agg(["size", "sum", "mean"]).to_csv(
            HERE / "results/screen_by_band.csv"
        )
    c.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]), *sys.argv[2:])
