# Perceived gameplay unfairness | Prospective guidelines after targeted review

One unit is one review. Read the whole text, including pinyin, sarcasm and the author's stance. Hide hours, recommendation, rule output and earlier labels. The question is whether the author attributes a gameplay disadvantage or advantage to intervention or bias. A label says nothing about whether manipulation occurred.

| Label | Decision rule | What to record |
|---|---|---|
| Y | The author asserts, suspects or clearly implies biased dealing, matching or outcomes. | Identify the phrase and distinguish explicit from implied attribution. For implied claims, explain why ordinary frustration alone is less plausible. |
| N | The author only describes an outcome, cost, skill, luck, insult or unrelated issue, or rejects the allegation. | Record the alternative reading if the case is close. |
| U | A plausible intervention claim and a non-intervention reading cannot be distinguished from the text. | Note the missing context. |

A suspected mechanism can qualify even when the author is unsure whether it exists. If the reader is unsure whether the author is suggesting a mechanism at all, use U. For payment claims, separate preferential treatment in matches from gacha cost or dissatisfaction with purchases.

## Calibration notes

- A5 (#387) was corrected to Y after the reviewer caught the romanized control allegation. Read the full line before deciding.
- A4 (#393) remains Y. The reviewer interpreted the collective reference to dealing in as irony about unfairness. A6 (#362) remains Y. The reviewer read fatalism as possible loss of agency through manipulation. Both are implied readings. Neither collective language nor fatalism alone should automatically trigger Y.
- Self-riichi followed by a deal-in does not itself establish attribution. Record who declared riichi, who drew or discarded, and whether the author implies a recurrent forced outcome. Keep a dangerous draw distinct from a deal-in.
- B1 (#361) remains Y by the reviewer's interpretation of 懂得都懂 as a general Chinese insinuation. The subject of the insinuation is unstated. Record this as a low-evidence interpretation. Never infer a specific community convention or automatically tag the phrase Y.
- B2 (#360) and B6 (#349) are both N. The reviewer corrected a rushed reading of B6. Duration, repetition and irony about 恶调 alone do not establish attribution. Seek a separate claim about who intervenes or what triggers the pattern.
- B8 (#219) remains N in the repeat review. The reviewer read the dangerous draws as a complaint about events. In #181 the reviewer inferred a recurring forced pattern. These are close judgments. An opponent's riichi and a dangerous draw alone cannot resolve the label. Record the exact words supporting a claimed mechanism and flag ambiguous interpretations for a second reader.

## Audit trail

This was a targeted repeat by the same person. Eight of 16 first-pass decisions matched frozen labels. After the A5 and B6 corrections, seven matched. The nine changes include five Y to N, three N to Y and one U to N. Do not extrapolate to all reviews or describe this as independent inter-rater reliability.

Run python3 adjudication.py ../../private from stage to reproduce results/adjudication_16.csv and results/adjudication_sensitivity.csv. Original labels, first-pass decisions and both clarifications remain separate. The sensitivity calculation replaces only the targeted labels in memory. Broad recall changes from 13/61 to 12/59. Two additional false positives (#349 and #360) bring the total to four, all triggered solely by 恶调. This post-hoc calculation cannot replace the original holdout evaluation. Keep the screen for example retrieval only.
