> Development sample of 100. See the [separate 200-review evaluation](../../data/annotation/validation_v2_metrics.csv) for the dashboard metrics.

# Mahjong Soul | Human validation of the fairness screen

**Decision.** Retain the frozen screen for finding examples. Do not estimate complaint rates, compare playtime groups or use its output as the dependent variable in a fairness regression yet. Separate recommendation and recorded-play analyses remain usable.

## Design and scope

One human reviewer labeled 100 Simplified Chinese Steam reviews from app 1329410, created in 2025 UTC and observed in December 2026. The sampling frame contained 10,210 nonblank reviews. A seeded random draw reserved 100 records for the AI pilot and a disjoint 100 for human validation. The labeling interface omitted review metadata, predictions and suggested answers. Text itself can reveal clues. The reviewer had participated in rubric development. These labels measure one person's interpretation of perceived intervention, not confirmed manipulation or inter-rater agreement.

The keyword screen in annotate.py is unchanged from 39a3d9b. All ten submitted batches matched the database and private backup. Text digests matched the frozen sample. No labels were changed during diagnosis.

## Results

| Human label | Hit | Miss | Total |
|---|---:|---:|---:|
| Yes | 5 | 15 | 20 |
| No | 0 | 58 | 58 |
| Uncertain | 2 | 20 | 22 |

The prespecified binary analysis excludes uncertain cases. Of 78 adjudicable records, accuracy was 80.77% (Wilson 95% interval 70.67–87.98%), versus 74.36% for always predicting No. Precision was 5/5 (100%, 56.55–100%), recall 5/20 (25%, 11.19–46.87%), specificity 58/58 (100%), negative predictive value 58/73 (79.45%), balanced accuracy 62.50% and F1 40.00%. Intervals describe sampling uncertainty only.

| Treatment of uncertain | N | Precision | Recall | F1 | Accuracy |
|---|---:|---:|---:|---:|---:|
| Exclude | 78 | 100% | 25% | 40% | 80.77% |
| All No | 100 | 71.43% | 25% | 37.04% | 83% |
| All Yes | 100 | 100% | 16.67% | 28.57% | 65% |

These scenarios are sensitivity checks, not corrections. The two uncertain hits were items 144 and 150. Neither counts as a confirmed false positive in the primary analysis.

## Miss review

The following buckets are exploratory diagnoses by item number, not additional human labels.

| Candidate reason | Missed items | Next action |
|---|---|---|
| Dealer targeting, intervening characters in a control phrase, or disbelief in randomness | 108, 142, 169, 170 | Test targeted phrase variants and negation on development data. |
| Spending linked to winning or preferential hands | 114, 132, 161 | Pair payment language with explicit in-match outcomes. Distinguish gacha and sunk costs. |
| Indirect language, ambiguous agent, or ordinary frustration close to the rubric boundary | 109, 121, 129, 139, 145, 146, 181, 185 | Check the attribution rule before expanding keywords. Separate opponent cheating from system bias. |

A match can be right for the wrong reason. Check 106 alongside 150 for dealer insults. Compare 185 and 194 for unfavorable streak terminology. Compare 181 to the calibration example about riichi and dealing in. Log any future adjudication separately.

## Consequences for the playtime question

| Steam hours | Clear cases | Human Yes | Detected Yes |
|---|---:|---:|---:|
| Under 10 | 15 | 2 | 1 |
| 10 to under 25 | 8 | 2 | 0 |
| 25 to under 75 | 23 | 5 | 1 |
| 75 to under 200 | 18 | 6 | 3 |
| 200+ | 14 | 5 | 0 |

The apparent drop in hits for the longest band could be a measurement artifact. Each band has only two to six human positives. Avoid ranking their true recall or inferring a playtime effect. The 656 hits across the frame are retrieval candidates only.

## Next evaluation

1. Freeze this baseline. Define when an implied allegation qualifies and when a short comment lacks evidence. Decide whether to flag low-information text separately.
2. Develop alternatives on the pilot and reviewed errors. Keep examples of payment without bias, ordinary bad luck and explicit denial as negative controls.
3. Lock the revised rules before a new blinded evaluation. Exclude previously inspected items, check normalized duplicate text across splits, and sample both hits and misses. If oversampling long-playtime reviews, use sampling weights for population estimates. Track uncertain share and errors by band. A second independent coder on ambiguous examples would help test consistency.

## Reproduction

From stage, run `python3 blind.py ../../private` to restore saved labels after a rebuild, then `python3 validate_human.py ../../private`. The evaluator checks the frozen source file, label backup and sample text digests, then reconciles counts with the original scorer. Results are in `results/human_v2_metrics.json`. This validation supersedes the pending status in the original checkpoint. No raw text or account identifiers are in this report.
