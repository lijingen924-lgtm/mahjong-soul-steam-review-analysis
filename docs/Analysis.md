# Mahjong Soul | Negative reviews and subsequent Steam playtime

**209 of 453 matched negative reviewers (46.1%) logged more Steam time between the September and December 2026 snapshots.** In December, 203 of those 209 still had a negative recommendation on record. Interview these reviewers to learn whether the criticism still reflects their experience.

[Executive summary](Executive_Summary.md) · [Language analysis](Language_EN.md) · [Offline dashboard](../visualization/Player_Research.html) · [Product decisions](product/Product_Decisions.md) · [Interview plan](product/Player_Interviews.md) · [Methods and reproduction](Methods.md)

Download the HTML and open it locally. Switch between any additional play and ten or more hours, or compare observed and adjusted recommendation rates.

## Three time windows

Among the same 453 critics, 348 (76.8%) had more time in December than at review, using the review-time value captured in September. Of the 244 without an increase between snapshots, 139 had added time before September collection and 105 had no increase in either period. In the final 14 days, 101 (22.3%) recorded minutes. The windows overlap. [Definitions and checks](validation/Window_Audit_EN.md)

## What the two snapshots show

September 2026 supplies the baseline vote for 2,000 global-edition reviews. Matching by app and review ID returned 1,979 in December. Of 461 negative reviews, eight lacked a match. They remain unknown.

| September to December change | Matched September critics | Negative in December | Positive in December |
|---|---:|---:|---:|
| No increase | 244 | 244 | 0 |
| 1 to 599 minutes | 117 | 113 | 4 |
| At least 600 minutes | 92 | 90 | 2 |
| Total | 453 | 447 | 6 |

The snapshots show the vote at each endpoint. They cannot show every edit, the reason for a return, consecutive losses, or a later departure. A review can stay negative simply because its author never revisited it. [SQL](../sql/vote_followup.sql) · [Independent check](../src/vote_followup.py) · [Counts](../data/analysis/vote_followup.csv)

## Why the language gap narrowed

Among negative reviewers, 91 of 170 who wrote reviews tagged Korean added time, compared with 76 of 185 tagged English. The English group had twice the share of reviewers below ten hours at review. This group was less likely to log more time in both languages.

| Comparison | English | Korean | Korean minus English |
|---|---:|---:|---:|
| Observed | 41.08% | 53.53% | +12.45 pp |
| Same distribution across five playtime bands | 45.59% | 48.14% | +2.55 pp |
| Model adjusting for band and creation month | 45.89% | 48.23% | +2.34 pp |

The model’s 95% interval spans −7.05 to +11.72 percentage points. Balance playtime when recruiting across languages. A language tag cannot identify nationality. [Reproduce the weighting](../data/language/language_bands.csv) · [Model results](../data/language/language_models.csv)

## How the samples fit together

```mermaid
flowchart TD
    A[2,000 September global reviews] --> B[1,979 December matches]
    A --> C[21 missing at follow-up]
    B --> D[453 negative at baseline]
    B --> E[1,526 positive at baseline]
    D --> F[209 added time between snapshots]
    D --> G[244 without an increase between snapshots]
    F --> H[203 still negative in December]
    F --> I[6 positive in December]
```

The edition comparison uses a separate calendar window. The human review of Simplified Chinese text evaluates a screening rule. Neither analysis identifies why those 209 critics logged additional minutes.

## Four questions and the evidence for each

- **RQ3 · Who added playtime?** 46.1% of matched negative reviewers and 60.4% of positive reviewers did. The raw gap of −14.28 percentage points narrowed to −4.35 after weighting both groups to the same distribution of additional minutes already accumulated by September. The comparison depends on the choice of controls. [Sensitivity analysis](../data/analysis/activity_contrasts.csv)

  Across both vote groups, recent activity rose from 11.5% for under 10 hours at review to 56.7% for 200+ hours. The interaction between vote and hours was inconclusive for recent activity (p = .469). [Time windows](../data/analysis/engagement_windows.csv) · [Interaction tests](../data/analysis/interactions.csv)

- **RQ1 · How does playtime relate to recommendations?** The September recommendation rate peaked at 83.5% in the 10 to under 25 hour group. At 200+ hours it was 60.8%. A separate spline comparison supported curvature after accounting for language and creation month. Different people populate each group. [SQL case](../sql/portfolio.sql) · [Model audit](validation/Audit_EN.md)
- **RQ2 · How do editions and languages differ?** Among reviews created from August 2024 through November 2026, 6,749/24,382 Chinese-edition and 3,236/3,941 global-edition reviews were positive at collection. Within the full global December snapshot, English and Korean review counts were 2,519 and 1,258, respectively. These denominators differ. Language cannot identify nationality. [Aligned window](../data/language/aligned.csv) · [Language breakdown](../data/language/languages.csv)
- **RQ4 · Can text reliably identify perceived unfairness?** In a separate Simplified Chinese sample, the frozen broad rule retrieved 13 of 61 human positives. The subsequent text-only logistic trial also missed too many concerns. Use the screen to find examples. No automated fairness rate enters the behavioral analysis. [Evaluation](../data/annotation/validation_v2_metrics.csv) · [Labeling guide](annotation/Annotation_Guidelines_EN.md)

## Explore the analysis

- [Start here](../START_HERE.md) for a reading order, interview practice and local verification.
- Follow the [schema](../sql/schema.sql), [follow-up SQL](../sql/vote_followup.sql) and [language query](../sql/language.sql) from one review per snapshot to aggregate tables.
- Check the [audit](validation/Audit_EN.md) for changes to the interpretation of the original analysis.

- [Verify four calculations](../sql/checks/answers.sql) with aggregate SQLite queries and compare the [release audit](validation/Release_Audit_EN.md).

## Engineering and ownership

Python and SQLite link review observations across waves. SQL handles cohort construction, grouped counts and missing matches. The original Tableau views cover the September analysis. The updated dashboard is a standalone HTML report.

Jingen Li framed the original analysis, contributed key README content, built the original Tableau views, reviewed AI-assisted code, assembled the files and published the original repository. He manually labeled 300 reviews, revisited 16 difficult cases and proposed the research priorities. The extension used AI assistance for implementation, testing and documentation.

The original Tableau topic charts use unvalidated keyword matches. Exclude them from conclusions. The release retains September scripts and tables and excludes the outdated topic preview. Use [the revised interpretation](validation/Audit_EN.md) for statistical claims. Avoid running the live collector against frozen data. Raw reviews, account IDs, label backups and the private database are excluded.

[Two-minute executive walkthrough](product/Executive_Walkthrough_EN.md) · [Tableau data](../visualization/tableau)
