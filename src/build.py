"""Build a private SQLite warehouse from two waves. No network or source edits."""

import json
import os
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from audit import FILE

HERE = Path(__file__).resolve().parent
OUT = HERE / "results"
SCHEMA = (HERE / "schema.sql").read_text()
QUERIES = (HERE / "analysis.sql").read_text()


def read_pages(base, app):
    seen = set()
    users = set()
    folder = base / "dec" / str(app)
    cursor = "*"
    counts = []
    complete = False
    pages = sorted(folder.glob("*.json"))
    assert pages
    data = []
    for i, file in enumerate(pages):
        assert not complete and int(file.stem) == i
        obj = json.loads(file.read_text())
        d = obj["response"]
        assert obj["params"]["cursor"] == cursor and obj["params"]["appid"] == app
        if i == 0:
            target = d["query_summary"]["total_reviews"]
            start = obj["utc"]
        cursor = d.get("cursor")
        rr = d.get("reviews", [])
        counts.append(len(rr))
        complete = not rr
        for x in rr:
            a = x["author"]
            rid = int(x["recommendationid"])
            if rid in seen:
                continue
            seen.add(rid)
            users.add(a["steamid"])
            assert type(x["voted_up"]) is bool
            data.append(
                (
                    app,
                    rid,
                    x["timestamp_created"],
                    "dec26",
                    obj["utc"],
                    x.get("timestamp_updated"),
                    x["language"],
                    x.get("review"),
                    int(x["voted_up"]),
                    a.get("playtime_at_review"),
                    a.get("playtime_forever"),
                    a.get("playtime_last_two_weeks"),
                    a.get("last_played"),
                    x["votes_up"],
                    x["votes_funny"],
                    x["comment_count"],
                )
            )
    return (
        data,
        users,
        dict(
            app=app,
            first_page_total=target,
            pages=len(pages),
            raw=sum(counts),
            unique_reviews=len(seen),
            users=len(users),
            end_observed=complete,
            first_utc=start,
            last_utc=obj["utc"],
            earliest_review=datetime.fromtimestamp(
                min(x[2] for x in data), timezone.utc
            ).isoformat(),
        ),
    )


def query_list():
    for sql in QUERIES.strip().split(";"):
        if sql.strip():
            title, query = sql.strip().split("\n", 1)
            yield title[3:], query


def build(base, partial=False):
    os.umask(0o077)
    path = base / "analysis.sqlite"
    tmp = base / "build.tmp"
    if tmp.exists():
        tmp.unlink()
    db = sqlite3.connect(tmp)
    db.execute("PRAGMA foreign_keys=ON")
    db.executescript(SCHEMA)
    db.executemany(
        "INSERT INTO app VALUES(?,?)",
        [(1329410, "Chinese edition"), (2739990, "Global edition")],
    )
    raw = pd.read_csv(base / FILE)
    assert raw.recommended.dtype == "bool"
    rows = [
        (
            2739990,
            r.review_id,
            r.timestamp_created,
            "sep26",
            None,
            None,
            r.language,
            r.review_text,
            int(r.recommended),
            r.playtime_at_review_minutes,
            r.total_playtime_minutes,
            None,
            None,
            r.helpful_votes,
            r.funny_votes,
            r.comment_count,
        )
        for r in raw.itertuples()
    ]
    meta = []
    users = []
    for app in (1329410, 2739990):
        more, u, m = read_pages(base, app)
        if not partial and not m["end_observed"]:
            raise RuntimeError("Incomplete pagination")
        rows.extend(more)
        meta.append(m)
        users.append(u)
    print("Users common to both editions", len(users[0] & users[1]))
    keys = {}
    values = []
    for a, r, t, *fields in rows:
        assert keys.setdefault((a, r), t) == t
        values.append((a, r, *fields))
    db.executemany(
        "INSERT INTO review VALUES(?,?,?)", [(a, r, t) for (a, r), t in keys.items()]
    )
    db.executemany(
        "INSERT INTO observation VALUES(" + ",".join(["?"] * 15) + ")", values
    )
    assert not db.execute("pragma foreign_key_check").fetchall()
    assert db.execute("pragma integrity_check").fetchone()[0] == "ok"
    assert db.execute("select count(*) from segments").fetchone()[0] == len(rows)
    tables = {k: pd.read_sql_query(q, db) for k, q in query_list()}
    assert tables["followup_summary"].original_n.sum() == 2000
    assert len(tables["heatmap"].query("wave=='sep26'")) == 14
    assert tables["bands"].n.sum() == len(rows)
    assert tables["monthly"].positive.sum() == sum(x[8] for x in rows)
    assert tables["monthly"].n.sum() == len(rows)
    print(pd.DataFrame(meta).to_string(index=False))
    for name, frame in tables.items():
        if name != "monthly" and name != "heatmap":
            print(frame.to_string(index=False))
    db.commit()
    db.close()
    tmp.replace(path)
    dest = base / "preview" if partial else OUT
    dest.mkdir(exist_ok=True)
    for name, frame in tables.items():
        frame.to_csv(dest / (name + ".csv"), index=False)
    pd.DataFrame(meta).assign(shared_users=len(users[0] & users[1])).to_csv(
        dest / "coverage.csv", index=False
    )

    # Workbench import files stay private. Use UTC, quote escaping and explicit NULL conversion.
    def export(name, header, records):
        with open(base / (name + ".tsv"), "w") as f:
            f.write("\t".join(header) + "\n")
            for row in records:
                f.write(
                    "\t".join(
                        "\\N"
                        if pd.isna(val)
                        else str(val)
                        .replace("\\", "\\\\")
                        .replace("\t", "\\t")
                        .replace("\n", "\\n")
                        .replace("\r", "\\r")
                        .replace("\0", "\\0")
                        for val in row
                    )
                    + "\n"
                )

    export(
        "review",
        ["app_id", "review_id", "created_utc"],
        [(a, r, t) for (a, r), t in keys.items()],
    )
    export(
        "observation",
        "app_id review_id wave fetched_utc updated_utc lang body recommended at_min total_min recent_min last_play helpful funny replies".split(),
        values,
    )


if __name__ == "__main__":
    build(Path(sys.argv[1]).resolve(), "--preview" in sys.argv)
