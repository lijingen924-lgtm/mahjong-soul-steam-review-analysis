"""Generate a standalone, aggregate-only stakeholder view."""

from html import escape
from pathlib import Path

import pandas as pd

R = Path(__file__).resolve().parent / "results"


def read(s):
    return pd.read_csv(R / (s + ".csv"))


def bars(items):
    return "".join(
        f'<div class="bar"><span>{escape(k)}</span><div><i style="width:{p}%;background:{color}"></i></div><b>{p:.1f}%</b><small>n={n:,}</small></div>'
        for k, p, color, n in items
    )


def table(d):
    return d.to_html(index=False, border=0, float_format=lambda v: f"{v:.2f}")


def main():
    df = read("followup_summary")
    neg, pos = list(df.itertuples())
    gap = read("behavior").iloc[0]
    h = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Mahjong Soul | Review & play</title><style>
*{box-sizing:border-box}body{background:#f4f4ef;color:#19333a;font:16px/1.5 -apple-system,Arial;margin:0}main{max-width:960px;margin:auto;padding:4vw}header{font-size:12px;text-transform:uppercase;letter-spacing:2px;color:#186d64}h1{font: bold clamp(33px,5vw,54px)/1.08 Georgia;margin:22px 0}h2{font-size:20px}section{border:1px solid #dae1df;background:white;padding:22px;border-radius:15px;margin:16px 0;break-inside:avoid}.bar{display:grid;grid-template-columns:105px 1fr 58px 76px;gap:8px;align-items:center;margin:12px 0;font-size:14px}.bar div{background:#edf0ec;border-radius:3px}i{display:block;height:20px;border-radius:3px}small,footer{color:#51666c}strong{color:#006d65}aside{border-left:4px solid #ce8348;padding:3px 15px;margin:20px 0}summary{cursor:pointer;font-weight:600}table{width:100%;font-size:13px;border-collapse:collapse}td,th{text-align:right;padding:6px;border-bottom:1px solid #ddd}details{overflow:auto;margin:18px 0} @media(max-width:530px){.bar{grid-template-columns:82px 1fr 45px 51px;font-size:12px;gap:4px}section{padding:12px}} </style><main>
<header>Mahjong Soul &nbsp; / &nbsp; Product analytics &nbsp; / &nbsp; Dec 2026</header>"""
    h += f"""<h1>Nearly half of negative reviewers logged more Steam time.</h1>
    <p>Of {neg.matched} matched international-edition reviewers who gave a negative vote in September’s snapshot, {neg.increased} logged additional minutes by December. Their follow-up rate was {abs(gap.raw_pp):.1f} percentage points below the positive group.</p>
    <section><h2>Additional Steam minutes between snapshots</h2>"""
    h += bars(
        [
            ("Negative", neg.increase_pct, "#be6941", neg.matched),
            ("Positive", pos.increase_pct, "#12766c", pos.matched),
        ]
    )
    h += (
        f"""<small>95% CI for negative minus positive: {gap.low_pp:.2f} to {gap.high_pp:.2f} pp. Matched 1,979 of 2,000 September reviews. Excludes 21 unmatched reviews.</small>
    <aside>Keep dissatisfied reviewers in feedback research. Separate complaints from disengagement and ask active critics what evidence would help them evaluate a disputed hand.</aside>
    <details><summary>Does the gap persist at higher thresholds?</summary>"""
        + table(
            read("behavior")[
                ["outcome", "neg_hits", "neg_n", "pos_hits", "pos_n", "raw_pp"]
            ]
        )
        + """<small>stable_at_vote restricts the comparison to unchanged vote and at-review minutes. recent14 measures December’s last two weeks.</small></details></section>
    <section><h2>Recommendation by Steam hours at review</h2><p>Common creation window · August 2024 through November 2026 UTC. Each bar is a separate group of reviews.</p>"""
    )
    for a, name, col in [
        (1329410, "Chinese edition", "#536b9d"),
        (2739990, "Global edition", "#12766c"),
    ]:
        h += f"<h3>{name} · {a}</h3>"
        h += bars(
            [
                (r.band[3:], 100 * r.mean, col, r.size)
                for r in read("aligned").itertuples()
                if r.app_id == a
            ]
        )
    h += (
        """<small>Edition, language mix and calendar effects overlap. A difference between editions cannot isolate a country or server effect.</small></section>
    <section><h2>Fairness claims need better labels</h2><p>In a 100-review Simplified Chinese pilot, a keyword screen found 10 of 20 AI-coded allegations among 94 clear cases. Six ambiguous reviews were set aside. Validate against independent human labels before reporting complaint rates.</p>
    <details><summary>Inspect coverage by edition and wave</summary>"""
        + table(read("overview")[["app_id", "wave", "n", "positive", "pct"]])
        + """</details></section><footer>Steam public reviews · self-selected reviewers · recorded Steam minutes only · no attribution of actual game manipulation, spend, or churn.</footer></main></html>"""
    )
    (R / "Brief.html").write_text(h)


if __name__ == "__main__":
    main()
