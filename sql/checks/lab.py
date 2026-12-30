"""Offline SQLite exercises using only aggregate counts. No third-party imports."""

import argparse
import csv
import sqlite3
from pathlib import Path

BASE = Path(__file__).resolve().parent
TABLES = {
    "votes": ("vote_followup", "change_band reviews matched negative_dec"),
    "languages": ("language_bands", "band lang n added"),
    "labels": ("validation_v2_metrics", "scenario screen tp fp fn tn"),
    "prior": ("activity_prior_band", "prior_band baseline_vote matched increased"),
}
EXPECTED = [
    (461, 453, 209, 203, 46.14),
    (12.45, 2.55),
    (13, 2, 48, 127, 86.67, 21.31),
    (-14.28, -4.35),
]


def load(db):
    for table, (file, cols) in TABLES.items():
        names = cols.split()
        fields = [
            k
            + (
                " TEXT"
                if k in ["change_band", "band", "lang", "scenario", "screen", "prior_band"]
                else " INTEGER"
            )
            for k in names
        ]
        db.execute(f"CREATE TABLE {table} ({','.join(fields)})")
        with (BASE.parent / "results" / (file + ".csv")).open(encoding="utf8") as f:
            for row in csv.DictReader(f):
                db.execute(
                    f"INSERT INTO {table} VALUES ({','.join('?' for _ in names)})",
                    [row[k] for k in names],
                )
        print(table, cols)
    db.commit()
    db.execute("PRAGMA query_only=ON")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "query",
        nargs="?",
        type=Path,
        help="Your SQL file with one SELECT or WITH query",
    )
    parser.add_argument("--task", type=int, choices=range(1, 5))
    args = parser.parse_args()
    if bool(args.task) != bool(args.query):
        parser.error(
            "Supply both a query file and --task, or neither to check all reference answers."
        )
    with sqlite3.connect(":memory:") as db:
        load(db)
        if args.query:
            tasks = [(args.task, args.query.read_text(encoding="utf8"))]
        else:
            sql = (BASE / "answers.sql").read_text(encoding="utf8")
            tasks = list(enumerate([s for s in sql.split(";") if s.strip()], 1))
            if len(tasks) != len(EXPECTED):
                raise ValueError("Incomplete reference SQL")
        for i, statement in tasks:
            cur = db.execute(statement)
            result = cur.fetchmany(2)
            print(i, [c[0] for c in cur.description], result)
            if result != [EXPECTED[i - 1]]:
                raise SystemExit(
                    "Check the population, denominator, column order and final rounding."
                )
            print("PASS")


if __name__ == "__main__":
    main()
