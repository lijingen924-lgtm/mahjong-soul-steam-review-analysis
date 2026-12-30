"""Build three independent Tableau sources and reconcile the published snapshot."""

from pathlib import Path

import pandas as pd

OUT = Path(__file__).resolve().parent
SRC = OUT.parent / "results"


def read(name):
    return pd.read_csv(SRC / f"{name}.csv")


def build():
    audit = read("interval_audit").set_index("vote")
    bands = read("activity_band")
    ref = read("portfolio").set_index("band").sort_index()
    outcomes = read("vote_followup").set_index("change_band")
    assert len(bands) == 10 and len(ref) == 5
    assert not bands.duplicated(["band", "baseline_vote"]).any()
    assert audit.index.is_unique and set(audit.index) == {0, 1}
    rows = []
    for vote, name in [(0, "Negative"), (1, "Positive")]:
        block = bands[bands.baseline_vote == vote].set_index("band").sort_index()
        assert block.index.equals(ref.index)
        x = audit.loc[vote]
        for field, metric in [
            ("eligible", "baseline"),
            ("matched", "matched"),
            ("increased", "follow"),
            ("recent_active", "recent"),
        ]:
            assert block[field].sum() == x[metric]
        assert (
            block.eligible == (ref.positive if vote else ref.reviews - ref.positive)
        ).all()
        assert x.follow == x.both + x.follow_only
        assert x.cumulative == x.follow + x.prior_only
        assert x.matched == x.cumulative + x.neither
        if not vote:
            assert (block.increased == ref.active_critics).all()
            assert (block.extra_10h == ref.critics_10h).all()
            assert (block.matched == ref.matched_negative).all()
        for order, (window, count) in enumerate(
            [
                ("September snapshot to December", x.follow),
                ("Review time to December", x.cumulative),
                ("Final 14 days", x.recent),
            ],
            1,
        ):
            rows.append([order, window, name, count, x.matched])
    assert (bands.groupby("band").matched.sum() == ref.matched).all()
    cols = ["eligible", "matched", "increased", "extra_10h", "recent_active"]
    b = bands[["band", "baseline_vote"] + cols].copy()
    assert (b[cols] == b[cols].astype(int)).all().all()
    assert (b.eligible >= b.matched).all()
    assert (b.matched >= b.increased).all()
    assert (b.increased >= b.extra_10h).all()
    assert (b.recent_active <= b.increased).all() and (b[cols] >= 0).all().all()
    b = b.astype(dict.fromkeys(cols, int))
    b["baseline_vote"] = b.baseline_vote.map({0: "Negative", 1: "Positive"})
    b["band_order"] = b.band.str[:2].astype(int)
    b["band"] = b.band.str[3:]
    b.columns = [
        "Hours",
        "Vote",
        "Baseline",
        "Matched",
        "Added",
        "Added10h",
        "Recent",
        "BandOrder",
    ]
    w = pd.DataFrame(
        rows, columns=["WindowOrder", "Period", "Vote", "WithTime", "Matched"]
    )
    o = outcomes.loc[
        ["no increase", "1-599 minutes", "600+ minutes"],
        ["matched", "negative_dec", "positive_dec"],
    ].copy()
    assert (o.matched == o.negative_dec + o.positive_dec).all()
    assert o.matched.sum() == audit.loc[0, "matched"] == 453
    assert o.iloc[1:].matched.sum() == audit.loc[0, "follow"] == 209
    assert (
        o.iloc[1:].negative_dec.sum()
        == audit.loc[0, "negative_at_end_of_follow_active"]
        == 203
    )
    assert (
        o.iloc[2].matched == ref.critics_10h.sum() == 92
        and o.iloc[2].negative_dec == 90
    )
    o.columns = ["Matched", "NegativeDec", "PositiveDec"]
    o.insert(0, "TimeAdded", ["None", "1 to 599 minutes", "600+ minutes"])
    o.insert(0, "TimeOrder", [1, 2, 3])
    for name, frame in [("ByHours", b), ("Windows", w), ("DecemberVotes", o)]:
        frame.to_csv(OUT / f"{name}.csv", index=False)
        print(name, len(frame), "rows")


if __name__ == "__main__":
    build()
