# Release review | 29 December 2026

> [Measurement update](Window_Audit_EN.md) · Follow-up means September to December. Historical English/Korean keyword charts and tests describe rule matches only. Do not use them to estimate player attitudes.

## What was verified

A disposable copy rebuilt the SQLite database from the frozen inputs and replayed the analysis without contacting Steam. All 917 input hashes matched. The 22 tests passed. The results directory matched the prior release except for elapsed time in tests.txt, which logs an earlier six-test subset. The optional MySQL check remains historical. The public exercises separately recalculate four findings from aggregate counts.

| Check | Result | Implication |
|---|---|---|
| September identity | The two files share 2,000 IDs and all common fields | Count the main extract once. September HTTP coverage and exact collection time remain unknown. |
| December coverage | 86,552 Chinese-edition and 4,607 global reviews retrieved | Report 91,159 review records. The first Chinese page reported six more than retrieval. The cause remains unknown. |
| Database grain | 93,159 observations and 91,180 distinct app/review keys | The difference is the 1,979 paired reviews. No estimate of unique players across apps follows from these counts. |
| Missing outcomes | 21 unmatched, including 8 of 461 critics | Keep missing outcomes separate. Assigning all eight zero or positive time bounds the baseline critic share at 45.34% to 47.07%. |
| Exposure | 51 review-time values and 15 votes changed among matches | Determine activity from the difference between cumulative totals. Preserve September voting groups. |
| Screen validity | 100 development labels and 200 held-out labels from the same person | A targeted repeat of 16 difficult examples is not independent inter-rater reliability. No automatic estimate of fairness prevalence. |

## Why the estimates differ

All gaps below use percentage points. Changing the comparison population or standardization changes the estimate.

| Contrast | Adjustment | Gap | Evidence |
|---|---|---:|---|
| Negative minus positive, any additional time | Observed | −14.28 | 209/453 vs 922/1,526 |
| Same | Common five-band distribution at review | −16.74 | activity_contrasts.csv |
| Same | Common distribution of minutes added from review to September | −4.35 | Fixed-weight bootstrap interval −9.28 to +0.72 |
| Same | Logistic standardization by review hours, language and creation month | −17.30 | behavior.csv |
| Korean minus English among critics | Observed | +12.45 | 91/170 vs 76/185 |
| Same | Common distribution of five bands at review | +2.55 | language_bands.csv |
| Same | Logistic standardization by band and month | +2.34 | Interval −7.05 to +11.72 |

The prior-activity measure can occur after a negative vote and depends on time available. It is a sensitivity analysis, not an adjustment that identifies a causal effect. The language pair was selected after inspecting the data. Report the adjusted interval alongside the estimate.

## Statistical decisions

- The grouped September model tests four playtime coefficients jointly. The spline comparison asks about curvature on log hours. Neither identifies a moment when an individual becomes dissatisfied.
- The original pooled Fisher test for a broad RNG dictionary yielded an odds ratio of 2.74 and Holm-adjusted p = .0041. The English and Korean tests separately did not pass correction. The counts measure keyword matches. The Chinese-language validation cannot calibrate that English/Korean dictionary.
- The follow-up vote-by-hours interaction for ten extra hours had raw p = .0465 and within-model Holm p = .233. Restricting to stable pairs gave .00935 before correction and .140 across all 15 tests. The selection rule uses later information. Treat this as exploratory.
- The label audit and language comparison use different samples. Future improvements to the screening rule need fresh data. No product uplift, retention effect, revenue effect or manipulation claim is supported.

Read [the source audit](Audit_EN.md), [language methods](../Language_EN.md) and [reproduction guide](../Methods.md) for detail.
