# Mahjong Soul | What happened after a negative Steam review?

**209 of 453 matched negative reviewers (46.1%) logged more Steam time between September and December 2026.** Of the 92 who added at least ten hours, 90 still had a negative recommendation on record in December.

[Dashboard](visualization/Player_Research.html) · [SQL queries](sql/checks/answers.sql) · [Database schema](sql/schema.sql) · [Full analysis](docs/Analysis.md) · [Product brief](docs/product/Product_Decisions.md)

![The share adding time was 16.2%, 42.4%, 51.1%, 73.6% and 71.9% across five increasing playtime groups.](visualization/critics.svg)

The two groups with at least 75 hours at review accounted for 64 of the 92 reviewers who added ten hours or more. These groups offer a starting point for interviews. Hours alone cannot establish skill or rank.

## What should the product team do?

Ask players whether they would recommend the game today **before** showing them their earlier review. An unchanged vote could reflect an unresolved concern or a review the player never revisited. The [proposed 12 interviews](docs/product/Player_Interviews.md) include reviewers with and without added time. No interviews or gameplay experiments have been conducted for this study.

## How the evidence was checked

| Question | Evidence | Implementation |
|---|---|---|
| Who entered the comparison? | 1,979 of 2,000 global Steam reviews matched by app and review ID. Eight of 461 negative reviews lacked a match and remain unknown. | [Snapshot join](sql/schema.sql) · [Vote counts](data/analysis/vote_followup.csv) |
| Why does the starting point matter? | Counting from the playtime recorded at review gives 76.8%. That includes 139 critics whose only increase came before the September snapshot. | [Window definitions](docs/validation/Window_Audit_EN.md) · [SQL](sql/interval_audit.sql) |
| Did review language matter? | The Korean minus English gap in added-time rates fell from 12.45 to 2.55 percentage points after balancing prior playtime. Language tags do not identify countries. | [Weights](data/language/language_bands.csv) · [Analysis](docs/Language_EN.md) |
| Can keywords identify perceived unfairness? | In a separate Simplified Chinese sample, a broad rule found 13 of 61 clear concerns. Its low recall rules out estimating prevalence from hits alone. | [Labeling rules](docs/annotation/Annotation_Guidelines_EN.md) · [Validation](data/annotation/validation_v2_metrics.csv) |

These estimates describe Steam reviewers. The snapshots cannot establish retention, churn, player motives or whether tiles were dealt fairly.

## Run the public checks

From the repository root, use Python 3.13 with its standard library. No API call or private data is needed.

```bash
python3 run.py check
```

The [check](tests/portfolio_check.py) runs the production SQL on synthetic edge cases, recomputes four results from published counts and verifies the chart. The first query should return 461 baseline critics, 453 matches, 209 increases, 203 still negative among those increases and 46.14%.

Download the dashboard HTML and open it locally to switch between any increase and at least ten hours. See the [reading guide](START_HERE.md) for the full test suite, [Tableau inputs](visualization/tableau) for aggregate CSVs and [methods](docs/Methods.md) for the scope of public verification. The original snapshots and account IDs are excluded. Model refits require private inputs.

## Project contributions

Jingen Li framed the study, built the original Tableau views, reviewed AI-assisted code, labeled 300 reviews and revisited 16 difficult cases. AI assisted with implementation, testing and documentation. The current dashboard uses HTML. The [method audit](docs/validation/Audit_EN.md) explains why the original Tableau topic comparisons were retired.
