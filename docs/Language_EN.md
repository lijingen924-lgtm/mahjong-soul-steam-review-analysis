# What a Steam language tag can tell us

## Global edition · The raw difference shrank when we compared similar play histories

The follow-up matched 185 of 189 English-tagged and 170 of 173 Korean-tagged September critics. Four English and three Korean reviews without a December match remain unknown. The comparison was selected after inspecting the counts and is exploratory.

| Share of critics with additional minutes | English | Korean | Korean minus English |
|---|---:|---:|---:|
| Observed | 76/185 (41.08%) | 91/170 (53.53%) | +12.45 pp |
| Same five-band distribution | 45.59% | 48.14% | +2.55 pp |
| Same band and creation-month distribution | 45.89% | 48.23% | +2.34 pp |
| Also standardize prior activity | 45.59% | 48.64% | +3.05 pp |

English critics had a larger share under ten hours at review (71/185 vs 33/170). In that band just 11/71 and 5/33 added minutes. Giving the groups the same band weights removed most of the observed gap. The unadjusted Newcombe 95% interval was +2.06 to +22.48 points. The model-adjusted interval was −7.05 to +11.72. These data leave substantial uncertainty about the direction of a remaining difference.

For activity in the final 14 days, 41/185 English critics and 42/170 Korean critics recorded minutes. The adjusted gap was −3.83 points (95% interval −12.06 to +4.39). In 1,615 matched reviews of both votes, language-by-vote likelihood-ratio tests gave p = .991 for any increase and .542 for recent activity after band and month adjustment. These tests ask whether the negative-versus-positive odds ratio differs by language. They do not test the difference between two groups of critics.

**Product decision.** Recruit across playtime bands within each language. Ask which language participants prefer for interviews, which edition they used and what led them to play again. These data do not justify a Korean-market retention intervention.

## Chinese edition · What happened after the global Steam launch?

The [Chinese Steam app](https://steamdb.info/app/1329410/) launched on July 15, 2020. For the [global Steam app](https://steamdb.info/app/2739990/), we use July 24, 2024 at 06:13:30 UTC. The [Steam store](https://store.steampowered.com/app/2739990/) shows July 23 in Pacific time. These dates refer to Steam availability only.

Our December snapshot contained 582 Chinese-edition reviews tagged English. Of those, 307 contained at least one Han character, 258 contained Latin letters without Han characters and 17 contained neither. Mixed text can include names or quotations. Romanized Chinese can use Latin letters. We found three candidates using narrow patterns chosen after reading examples. This count cannot estimate how common pinyin is or identify anyone's first language.

| Reviews created before global launch | Reviews | Last Chinese-edition play at or after launch |
|---|---:|---:|
| All tagged English | 386 | 288 |
| Latin letters without Han characters | 180 | 127 |
| Subset with at least three distinct English cue words | 56 | 44 |
| Same cues and last review update before launch | 53 | 41 |

Rows overlap. Using August 1 instead of the launch instant leaves 287 of 386 with later play. Among the original 386, 49 recorded minutes in the 14 days before December collection. The data support later activity on the Chinese Steam app. They cannot identify adoption of the global app, reasons for selecting the Chinese app, continuous activity or player nationality. The other 196 tagged reviews were created at or after launch. A creation date does not identify first play. This timeline uses only Chinese-edition records. A separate coverage check counted accounts shared across editions. It cannot identify migration.

## RQ2 · Match calendar windows before comparing editions

Reviews created August 2024 through November 2026 UTC, using the December vote and language. The same date range cannot equalize audience composition.

| Edition | Language tag | Recommended | Containing Han characters |
|---|---|---:|---:|
| Chinese | English | 56/185 (30.27%) | 104/185 |
| Global | English | 1,804/2,089 (86.36%) | 17/2,089 |
| Chinese | Simplified Chinese | 6,205/22,286 (27.84%) | 20,968/22,286 |
| Global | Simplified Chinese | 34/87 (39.08%) | 77/87 |

The full-history Simplified Chinese rates looked close (43.47% and 40.45%). That impression changes under calendar alignment. The small global sample warrants caution. The English tags also cover substantially different text across editions.

## Reproduction

Run language.py on the scratch database after the follow-up view exists. language.sql keeps September tags and unmatched rows. In language_activity.csv, negative = 1 denotes a negative vote and groups below 50 matched reviews are pooled. The band weights in language_bands.csv use all 355 critics. Sum weighted by language. The logistic models include both votes, their interaction with language, common band and month effects and optionally prior added minutes grouped as 0, 1–599 or 600+. Predict both language values across the same 355 critics and average. Some individual months lack critics in one group, so fitted rates rely on shared effects. Adjusted intervals use the delta method with the observed covariate mix held fixed. Holm columns cover two outcomes within each specification and all six interaction tests. They do not account for choosing the language pair after inspection.

The two timeline tables use December text. The restricted table requires the last update to precede launch, even if the review was edited earlier. Cue words and script ranges are explicit in language.py. This is a diagnostic check only. No automatic fairness labels, raw text, IDs or account profiles enter the exports.
