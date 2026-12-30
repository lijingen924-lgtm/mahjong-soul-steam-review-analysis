"""Offline portfolio checks. No third-party packages, network or private inputs."""

import csv
import sqlite3
import subprocess
import sys
from contextlib import closing
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parent


def check(actual, expected):
    if actual != expected:
        raise ValueError(f"Expected {expected!r}, got {actual!r}")


def query(name):
    return (ROOT / name).read_text(encoding="utf-8")


def exercise(db):
    db.execute("PRAGMA foreign_keys=ON")
    db.executescript(query("schema.sql"))
    app = 2739990
    db.executemany("INSERT INTO app VALUES (?,?)", [(app, "Global"), (1, "Test")])
    # Synthetic records only. One review ID repeats across apps.
    for key, rid, change, vote in [
        (app, 1, 0, 0),
        (app, 2, 599, 0),
        (app, 3, 600, 0),
        (app, 4, None, 0),
        (app, 5, 600, 1),
        (1, 4, 600, 0),
        (app, 6, -1, 0),
    ]:
        db.execute("INSERT INTO review VALUES (?,?,0)", (key, rid))
        for wave in ["sep26", "dec26"]:
            later = wave == "dec26"
            if later and change is None:
                continue
            db.execute(
                """INSERT INTO observation
                (app_id,review_id,wave,lang,recommended,at_min,total_min,helpful,funny,replies)
                VALUES (?,?,?,'english',?,?,?,0,0,0)""",
                (
                    key,
                    rid,
                    wave,
                    int(rid == 3) if later else vote,
                    610 if later else 590,
                    700 + change if later else 700,
                ),
            )
    rows = db.execute(query("interval_audit.sql")).fetchall()
    check(len(rows), 6)
    check(rows[2], (3, 0, 110, 600, 710, 690, None, 1, 1))
    check(rows[3], (4, 0, 110, None, None, None, None, None, None))
    check(
        db.execute(query("vote_followup.sql")).fetchall(),
        [
            ("1-599 minutes", 1, 1, 1, 0, 0),
            ("600+ minutes", 1, 1, 0, 1, 0),
            ("invalid", 1, 1, 1, 0, 0),
            ("no increase", 1, 1, 1, 0, 0),
            ("unmatched", 1, 0, 0, 0, 0),
        ],
    )
    print(
        "PASS synthetic SQL: app isolation, missing match, changed baseline, 0/599/600 and invalid minutes"
    )


def preview():
    with (ROOT / "results/portfolio.csv").open(encoding="utf-8") as f:
        data = list(csv.DictReader(f))
    check(
        [r["band"] for r in data],
        ["01 <10", "02 10-<25", "03 25-<75", "04 75-<200", "05 200+"],
    )
    check(
        [
            sum(int(r[k]) for r in data)
            for k in ("active_critics", "matched_negative", "critics_10h")
        ],
        [209, 453, 92],
    )
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 362" width="960" height="362">',
        "<title>Share of matched September critics who added Steam time by December</title>",
        '<rect width="960" height="362" fill="#fcfbf8"/>',
        '<g fill="#162d46" font-family="Arial, sans-serif" font-size="20">',
        '<text x="28" y="44" font-family="Georgia, serif" font-size="30">Who logged more Steam time by December?</text>',
        '<g fill="#565c61" font-size="16"><text x="28" y="86">Hours at review</text><text x="218" y="86">0%</text><text x="468" y="86" text-anchor="middle">50%</text><text x="718" y="86" text-anchor="end">100%</text><text x="932" y="86" text-anchor="end">Added / matched</text></g>',
        '<path d="M218 100V298 M468 100V298 M718 100V298" stroke="#c7c8c6"/>',
    ]
    for i, (r, label) in enumerate(
        zip(
            data,
            ["Under 10", "10 to under 25", "25 to under 75", "75 to under 200", "200+"],
            strict=True,
        )
    ):
        y = 126 + 40 * i
        n, d = int(r["active_critics"]), int(r["matched_negative"])
        svg.append(
            f'<text x="28" y="{y}">{label}</text><rect x="218" y="{y - 15}" width="{500 * n / d:.2f}" height="16" fill="#b53b23"/><text x="800" y="{y}" text-anchor="end" font-weight="700">{n / d:.1%}</text><text x="932" y="{y}" text-anchor="end">{n} / {d}</text>'
        )
    svg.append(
        '<text x="28" y="338" font-size="17">Global Steam edition  ·  Negative vote in September 2026  ·  At least one extra minute by December</text></g></svg>'
    )
    return "\n".join(svg) + "\n"


if __name__ == "__main__":
    with closing(sqlite3.connect(":memory:")) as conn:
        exercise(conn)
    subprocess.run([sys.executable, str(ROOT / "practice/lab.py")], check=True)
    chart = preview()
    ET.fromstring(chart)
    check(query("results/critics.svg"), chart)
    print("PASS README figure matches aggregate counts")
