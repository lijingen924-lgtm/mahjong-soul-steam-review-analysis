"""Collect public reviews to immutable, resumable local page files."""

import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

URL = "https://api.steampowered.com/IUserReviewsService/GetAppReviews/v1/"


def collect(app, root):
    folder = Path(root) / str(app)
    folder.mkdir(parents=True, exist_ok=True)
    s = requests.Session()
    s.mount(
        "https://",
        HTTPAdapter(
            max_retries=Retry(
                total=5, backoff_factor=2, status_forcelist=[429, 500, 502, 503, 504]
            )
        ),
    )
    cursor = "*"
    seen = set()
    for i in range(5000):
        f = folder / f"{i:04}.json"
        params = dict(
            appid=app,
            filter=1,
            languages=["all"],
            purchase_type=1,
            review_type=0,
            num_per_page=100,
            cursor=cursor,
            filter_offtopic_activity=True,
        )
        if f.exists():
            obj = json.loads(f.read_text())
            assert obj["params"] == params
        else:
            r = s.get(URL, params={"input_json": json.dumps(params)}, timeout=35)
            r.raise_for_status()
            d = r.json()["response"]
            if not isinstance(d.get("reviews", []), list) or (
                "reviews" not in d
                and d.get("query_summary", {}).get("num_reviews") != 0
            ):
                raise ValueError(
                    str(list(d.keys())) + " " + str(d.get("query_summary"))
                )
            obj = dict(
                params=params, utc=datetime.now(timezone.utc).isoformat(), response=d
            )
            tmp = f.with_suffix(".tmp")
            tmp.write_text(json.dumps(obj, ensure_ascii=False))
            tmp.replace(f)
            time.sleep(0.35)
        d = obj["response"]
        rows = d.get("reviews", [])
        if i % 20 == 0 or not rows:
            print(app, i, len(seen), d.get("query_summary"), flush=True)
        if not rows:
            return
        old = len(seen)
        seen.update(x["recommendationid"] for x in rows)
        if old == len(seen) or cursor == d.get("cursor"):
            raise RuntimeError("Stalled pagination")
        cursor = d["cursor"]
    raise RuntimeError("Page limit reached")


if __name__ == "__main__":
    os.umask(0o077)
    collect(int(sys.argv[1]), sys.argv[2])
