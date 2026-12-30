"""Create a standalone, aggregate-only product dashboard."""

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent / "results"


def main(path):
    t = pd.read_csv(ROOT / "portfolio.csv")
    assert t.critics_10h.sum() == 92 and t.active_critics.sum() == 209
    assert t.iloc[3:].critics_10h.sum() == 64
    votes = pd.read_csv(ROOT / "vote_followup.csv").set_index("change_band")
    added = votes.loc[["1-599 minutes", "600+ minutes"]]
    assert added.reviews.sum() == 209 and added.negative_dec.sum() == 203
    assert votes.matched.sum() == 453 and votes.reviews.sum() == 461
    labels = ["Under 10", "10–<25", "25–<75", "75–<200", "200+"]

    def chart(col, den=None, num=None):
        count_label = "Group n" if num is None else "Count / N"
        rows = f'<div class="axis"><span>Hours</span><span><span>0%</span><span>50%</span><span>100%</span></span><span>Share</span><span>{count_label}</span></div>'
        for label, (_, r) in zip(labels, t.iterrows(), strict=True):
            pct = r[col] if col else 100 * r[num] / r[den]
            detail = f"{r[num]:,} / {r[den]:,}" if num else f"n = {r.reviews:,}"
            rows += f'<div class="bar"><span>{label}</span><div><i style="width:{pct:.3f}%"></i></div><b>{pct:.1f}%</b><small>{detail}</small></div>'
        return rows

    def switch(key, options):
        return "".join(
            f'<input type="radio" name="{key}" id="{key}{i}" {"checked" if i == 0 else ""}><label for="{key}{i}">{title}</label><section data-print-title="{title}">{bars}<p>{note}</p></section>'
            for i, (title, bars, note) in enumerate(options)
        )

    activity = switch(
        "activity",
        [
            (
                "Any increase",
                chart("active_pct", "matched_negative", "active_critics"),
                "Each rate uses matched negative reviewers in the same playtime group. Hours refer to Steam time at review.",
            ),
            (
                "10+ more hours",
                chart(None, "matched_negative", "critics_10h"),
                "Each rate shows the share of matched negative reviewers in that group who added at least 600 minutes.",
            ),
        ],
    )
    vote = switch(
        "vote",
        [
            (
                "Observed",
                chart("observed_pct", "reviews", "positive"),
                "All 2,000 September reviews are included, even if a December match was unavailable.",
            ),
            (
                "Adjusted",
                chart("adjusted_pct"),
                "Model estimates share the September language and review-month mix. Sample counts describe the observed groups. The adjusted 200+ group is 12.54 points below the under-10 group (approximate 95% interval −20.46 to −4.61).",
            ),
        ],
    )

    template = Path(__file__).with_name("editorial.html").read_text()
    h = template.replace("{{activity}}", activity).replace("{{vote}}", vote)
    w = pd.read_csv(ROOT / "engagement_windows.csv").query("grouping == 'band'")
    assert w.n.sum() == 1979 and w.recent.sum() == 559 and w.both.sum() == 546
    rows = "".join(
        f'<tr><th scope="row">{label}</th><td>{r.n}</td><td>{r.recent}</td>'
        f"<td>{r.recent_pct:.1f}%</td><td>{r.both}</td><td>{r.active_median_min:.0f}</td></tr>"
        for label, r in zip(labels, w.itertuples(), strict=True)
    )
    h = h.replace("{{windows}}", rows)
    models = (
        pd.read_csv(ROOT / "language_models.csv")
        .query("outcome=='increase'")
        .set_index("spec")
    )
    bands = (
        pd.read_csv(ROOT / "language_bands.csv").groupby("lang").weighted.sum() * 100
    )
    raw, adj = models.loc["raw"], models.loc["adjusted"]
    data = [
        ("Observed", raw.english_pct, raw.korean_pct),
        ("Same hours mix", bands.english, bands.koreana),
        ("Same hours and month mix", adj.english_pct, adj.korean_pct),
    ]
    h = h.replace(
        "{{language}}",
        "".join(
            f'<tr><th scope="row">{label}</th><td>{en:.2f}%</td><td>{ko:.2f}%</td><td>{ko - en:+.2f}</td></tr>'
            for label, en, ko in data
        ),
    )
    validation = pd.read_csv(ROOT / "validation_v2_metrics.csv")
    (v,) = validation.query("scenario == 'clear' and screen == 'broad'").itertuples(
        index=False
    )
    assert (v.total, v.uncertain, v.tp, v.fn, v.fp, v.tn) == (200, 10, 13, 48, 2, 127)
    cells = [("Fairness concern", v.tp, v.fn), ("No fairness concern", v.fp, v.tn)]
    h = h.replace(
        "{{validation}}",
        "".join(
            f'<tr><th scope="row">{label}</th><td>{flag}</td><td>{skip}</td><td>{flag + skip}</td></tr>'
            for label, flag, skip in cells
        ),
    )
    periods = pd.read_csv(ROOT / "interval_audit.csv").set_index("vote")
    assert periods.loc[
        0, ["matched", "neither", "prior_only", "follow_only", "both", "revised"]
    ].tolist() == [453, 105, 139, 11, 198, 346]
    assert periods[["cumulative", "follow", "recent"]].values.tolist() == [
        [348, 209, 101],
        [1427, 922, 458],
    ]
    html = ""
    for key, title in [
        ("follow", "From September snapshot"),
        ("cumulative", "From review time"),
        ("recent", "Final 14 days"),
    ]:
        row_class = ' class="primary-period"' if key == "follow" else ""
        html += f'<tr{row_class}><th scope="row">{title}</th>'
        for vote in [0, 1]:
            n = periods.loc[vote, key]
            den = periods.loc[vote, "matched"]
            html += f"<td>{n:,}/{den:,} <span>({100 * n / den:.1f}%)</span></td>"
        html += "</tr>"
    h = h.replace("{{periods}}", html)
    assert (added.negative_dec + added.positive_dec == added.matched).all()
    assert tuple(added.loc["600+ minutes", ["matched", "negative_dec"]]) == (92, 90)
    counts = ""
    for name, row in zip(["1–599 min", "600+ min"], added.itertuples(), strict=True):
        counts += (
            f'<tr><th scope="row">{name}</th><td>{row.matched}</td>'
            f"<td>{row.negative_dec}</td><td>{row.positive_dec}</td></tr>"
        )
    h = h.replace("{{december_votes}}", counts)
    assert "{{" not in h
    path.write_text(h, encoding="utf-8")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
