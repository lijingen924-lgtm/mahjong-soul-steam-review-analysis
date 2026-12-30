# Which clock does each measure use?

The September vote defines the group. The vote at publication is unknown for edited reviews. Each row represents one matched global review. An increase means at least one recorded minute and need not imply a separate session.

| Measure through December 2026 | Negative in September | Positive in September |
|---|---:|---:|
| **Above the September snapshot total** | **209/453 (46.1%)** | **922/1,526 (60.4%)** |
| Above the review-time total recorded in September | 348/453 (76.8%) | 1,427/1,526 (93.5%) |
| Positive minutes in the final 14 days | 101/453 (22.3%) | 458/1,526 (30.0%) |

Use the September snapshot as the main baseline. The September collection time is known only to the month. The cumulative measure from review time allows older reviews more time to accumulate minutes. The final 14 days fall inside the follow-up. Never add these rows together. None identifies fixed-day retention, continuous play or churn.

| Review to September | September to December | Negative | Positive |
|---|---|---:|---:|
| No increase | No increase | 105 | 99 |
| Increase | No increase | 139 | 505 |
| No increase | Increase | 11 | 25 |
| Increase | Increase | 198 | 897 |

The 244 critics without a follow-up increase include 139 with earlier minutes. Hold the September review-time value fixed. In December, Steam reported a different review-time value for 22 critics and 29 positive reviewers. Substituting these values changes the cumulative counts to 346 and 1,424. It leaves the snapshot difference unchanged.

## Independent checks

[SQL](../../sql/interval_audit.sql) keeps missing matches. [Python](../../src/interval_audit.py) compares each result to the September CSV and December JSON, verifies the identity between the two increments and their sum, and reconciles counts against activity_prior_band.csv. The [export](../../data/analysis/interval_audit.csv) uses vote 0 for negative and 1 for positive. In this export, both means review-to-September and September-to-December. In windows_by_vote.csv the two segments are instead entirely within follow-up, separated by the start of the last 14 days.

## Historical text analysis

Retire the original English/Korean topic percentages from product conclusions. The [diagnostic export](../../data/audit/legacy_diagnostics.csv) preserves sensitivity results for auditing only. Seven short counterexamples reproduce the boundary and substring problems. For example, 접 in 접속 or 직접 triggered the old frustration rule. 욕심 and 핵심 show possible collisions. English word boundaries missed frustrating, sucks and cheaters.

The rule flagged 33 of 54 reviews at 200+ hours and 63 of 308 below 200 hours. Excluding two Korean contexts reduced the second count to 60. Adding selected English inflections brought it to 65. The first count stayed at 33. These are post-hoc diagnostic variants without validated ground truth. They cannot measure how many players experienced frustration. A separate Chinese-language evaluation cannot validate the original bilingual rule. No rule was promoted or used to reclassify people.
