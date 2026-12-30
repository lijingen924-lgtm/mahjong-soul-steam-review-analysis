# Source and methods audit

> [Measurement update](Window_Audit_EN.md) · Follow-up means September to December. Historical English/Korean keyword charts and tests describe rule matches only. Do not use them to estimate player attitudes.

## Evidence boundary

The local TAC 180 project and the remote main branch were at 43daa3d3fabe5ee5c4754455f4c2e440751c7ed3. All 18 tracked files matched byte for byte. The local private sample CSV shares all 2,000 IDs and all common columns with the main extract. Exclude it from counts. The first release has seven commits. No raw CSV is tracked. Both dashboard previews were reviewed as images. No editable Tableau workbook was in the project directory. Live filter behavior was not tested.

The audit ran the original collector offline using the saved fields reconstructed as twenty 100-row response pages, then ran all four downstream scripts in a temporary directory. The frozen data and eight exported tables agreed within numeric tolerance. This verifies transformations on a fixed extract, not completeness of September's HTTP retrieval. See results/audit.txt for the checksum.

## Findings by original component

| Component | Verdict and incremental changes |
|---|---|
| Steam_reviews_global.py | Recent capped sample, truncated before deduplication. Rerunning against live Steam changes the sample and can overwrite files. V2 collects both editions in separate resumable directories, checks cursors and keeps first observation per key. The new API uses numeric enums and input_json. Neither original purchase field measures in-game spend. |
| logistic_analysis.py | Reproduced adjusted OR 0.9626 (0.8652–1.0710), p=.4842, per SD of log1p(hours). Both store flags were constant. The old script drops missing flag rows before deciding whether to use those controls. This had no impact here. Do not apply the old missingness rule to new waves. |
| playtime_group_analysis.py | Five bins use left-inclusive cutoffs, so rename “Over 200” to “200+”. The omnibus LR statistic 30.277 on 4 df compares bins with no playtime. The original README overstates that test as proof of nonlinearity. A separate natural spline comparison on log1p(hours) gave LR 70.040 on 3 df. This exploratory check remained consistent when omitting partial months or the top 1% of hours. |
| Language summaries and playtime_language_analysis.py | All 22 languages are in the September overview. The main cut is 50 reviews per language and the chart cut is 20 per cell. The script exported 24 cells, 14 eligible for the dashboard. The new SQL explicitly applies both cuts. Language is a review attribute. |
| review_topic_analysis.py | Original 2×2 tables reproduce. The code sends any unrecognized group, including missing hours, to the lower group. No missing hours here. The meme flag was only printed. We reran the five tests without flagged text and separately by language. Exact p-values and Holm adjustments appear in fisher.csv. |
| Dashboard previews | Recommendation bars and heatmap agree with the CSVs. The grouped LR claim and labels need the qualifications above. Topic bars should say “keyword matches among negative reviews.” The root README and PNGs are historical artifacts. |

## Why a successful replication changes the interpretation

Among 362 English and Korean negatives, the old RNG screen matched 26/54 versus 78/308 (OR 2.738, Holm p=.00413). English alone matched 5/18 versus 27/171, Korean 21/36 versus 51/137. The language mix changes with playtime. Neither language-specific RNG test passes its five-test adjustment. The pooled result describes a broad dictionary. Korean terms for riichi, winning, rank points and dealing in do not establish allegations. A nationality term cannot identify cheating. English “luck” and “random” are similarly ambiguous. The original word boundary around “frustrat” misses common suffixes. Keep the original tests as a baseline only.

Removing the legacy meme matches gives 26/48 versus 78/303. Excluding those comments cannot guarantee literal meaning. Five pooled tests form the primary exploratory family. Subset tests correct within each five-theme family and remain sensitivity checks. Exact-zero displays in the old CSV are rounding artifacts.

## Recommended wording for the legacy analysis

Recommendation odds differed across five playtime groups after adjusting for language group and creation month (LR p < .001). Relative to under 10 hours, adjusted odds were higher at 10–<25 hours (OR 1.62) and lower at 200+ hours (OR 0.53). These are comparisons among self-selected reviews.

## References

- [Original repository at the audited revision](https://github.com/lijingen924-lgtm/mahjong-soul-steam-review-analysis/tree/43daa3d3fabe5ee5c4754455f4c2e440751c7ed3)
- [Steam review fields and pagination](https://partner.steamgames.com/doc/webapi/IUserReviewsService)
- [Chinese edition](https://store.steampowered.com/app/1329410/) and [global edition](https://store.steampowered.com/app/2739990/)

## September model interpretation refresh

The independent SQL reconstruction reproduces the 4 df grouped test (30.277) and 3 df spline curvature test (70.040). Standardizing the grouped logistic model over the same 2,000 language and creation-month combinations gives 75.74%, 83.17%, 79.75%, 74.71% and 63.20% positive across the five bands. Adjusted gaps versus under ten hours are +7.43 points (10–<25 hours, 95% CI +2.48 to +12.39) and −12.54 points (200+, −20.46 to −4.61). These are between-review contrasts. Neither the peak nor the decline identifies a causal milestone.
