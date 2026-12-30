"""Compare a targeted same-rater review with frozen labels, without rescoring."""

import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

from diagnose_v2 import OUT, sha
from evaluate_holdout import LABEL_SHA, SCREENS, evaluate, load


def run(base):
    d = load(base).set_index("item")
    plan = base / "v2_adjudication_plan_16.json"
    spec = json.loads(plan.read_text())
    assert spec["source_labels_sha256"] == LABEL_SHA
    assert len({x["item"] for x in spec["items"]}) == 16
    codes = [k + str(i) for k in "AB" for i in range(1, 9)]
    assert [x["code"] for x in spec["items"]] == codes

    def read(name):
        r = json.loads((base / f"v2_adjudication_{name}.json").read_text())
        assert r["plan_sha256"] == sha(plan) and r["reviewer"] == "human"
        return r

    first = read("A")["labels"] | read("B")["labels"]
    assert set(first) == set(codes) and set(first.values()) <= set("YNU")
    latest = first.copy()
    noted = set()
    for n in ("01", "02"):
        record = read("clarifications_" + n)
        assert set(record["changes"]) <= set(record["notes"]) <= set(codes)
        noted.update(record["notes"])
        for code, change in record["changes"].items():
            assert latest[code] == change["from"] and change["to"] in set("YNU")
            latest[code] = change["to"]
    rows = []
    for x in spec["items"]:
        i, k = x["item"], x["code"]
        assert hashlib.sha256(d.at[i, "body"].encode()).hexdigest() == x["body_sha256"]
        old = d.at[i, "label"][0].upper()
        rows.append([k, i, old, first[k], latest[k], k in noted])
    t = pd.DataFrame(
        rows, columns=["code", "item", "frozen", "first_pass", "clarified", "has_note"]
    )
    t.to_csv(OUT / "adjudication_16.csv", index=False)
    # Post-hoc sensitivity only. Keep the original evaluation untouched.
    revised = d.copy()
    revised.loc[t.item, "label"] = t.clarified.map(
        {"Y": "yes", "N": "no", "U": "uncertain"}
    ).to_numpy()
    checks = []
    for version, data in [("frozen", d), ("targeted_recheck", revised)]:
        for rule in SCREENS:
            row = evaluate(data, rule, include_f1_ci=False)
            checks.append(
                {
                    "version": version,
                    **{
                        k: row[k]
                        for k in (
                            "screen",
                            "n",
                            "tp",
                            "fp",
                            "fn",
                            "tn",
                            "precision",
                            "recall",
                            "f1",
                        )
                    },
                }
            )
    pd.DataFrame(checks).round(6).to_csv(
        OUT / "adjudication_sensitivity.csv", index=False
    )
    for col in ["first_pass", "clarified"]:
        print(col, (t.frozen == t[col]).sum(), "unchanged")
        print(pd.crosstab(t.frozen, t[col]))


if __name__ == "__main__":
    run(Path(sys.argv[1]))
