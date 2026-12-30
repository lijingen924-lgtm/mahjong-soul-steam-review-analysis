# Mahjong Soul | What should the team investigate first?

**Decision brief · 29 December 2026 · Proposed research**

Start by interviewing September critics who added minutes by December. Defer changes to dealing, ranking and reward systems. The current data cannot identify a defect or determine why someone returned.

## What changes the decision

Of 461 September critics on the global Steam edition, 453 matched in December. Of these, 209 logged additional minutes between snapshots and 203 of those still showed a negative vote. A stale review and a continuing concern can look identical. Ask for current recommendation intent before showing participants their previous comments.

The difference in subsequent play between Korean and English critics fell from 12.45 to 2.55 percentage points after weighting both groups to the same playtime mix. Balance play histories within interview languages. Ask for the preferred language and edition directly.

A separate Simplified Chinese keyword screen identified only 13 of 61 clear human positives. Use it for examples only. Recruit beyond keyword hits and avoid attributing fairness complaints to the 209 global reviewers.

## Distinguish a break from a decision to leave

A single design reflection raised three possibilities for interviews. These prompts are outside the Steam sample and the proposed interviews. They have no frequency estimates.

1. A player may finish fourth without dealing into another player's winning hand, end the session and return later. Ask what they had planned before the match, when they next played and why. Returning does not establish that frustration subsided or that rank motivated the return.
2. A player may open a replay out of boredom or to understand a deal-in. Ask what they hoped to learn before asking about fairness. A replay open alone cannot distinguish curiosity, learning and suspicion.
3. A player may find no clear anomaly in the revealed wall and still have doubts. Measure understanding of the decision and confidence in the system separately. A replay of one hand cannot validate the distribution of deals.

## First round

Recruit six September critics who added Steam minutes between the September and December snapshots, three positive reviewers who also added minutes and three critics with no increase between snapshots. Within the last three, seek both earlier-only activity and no increase in either period. Confirm timelines voluntarily, record uncertainty and avoid contacting dataset accounts. Ask participants to reconstruct the last decision to play or take a break. Record format, time available, goals and other platforms. Seek examples that contradict each explanation.

| What participants report | Product owner and next step | Evidence that would change the decision |
|---|---|---|
| A disappointing finish prompts a pause followed by a return | Research compares a frustrating match with a similar ordinary match for the same player | Record planned stopping time, actual exit, next play and other platforms. If sessions ended as planned, revisit the frustration explanation. |
| Players understand the hand but still question the process | Community and QA collect specific questions about dealing and evidence | Check any technical claims against the relevant edition and version before responding. Do not present a replay as proof of fairness. |
| Their opinion changed but their public vote stayed untouched | Player research compares current intent with review history | If these diverge, measure current attitudes separately and avoid treating old votes as current sentiment. |
| Players return to pursue a rank goal despite frustration | Analytics requests consented match histories and a short diary | Check whether return patterns differ near rank thresholds within comparable ranks and formats. Without those data, leave the mechanism open. |
| Different participants struggle to reconstruct the same decision | UX tests one optional replay explanation | Advance only if the misunderstanding recurs and a prototype improves understanding without encouraging hindsight bias. |
| A specific result appears inconsistent with the rules | QA records the version, mode, steps, expected result and observed result | Escalate reproducible discrepancies for technical review. A user interview cannot verify biased dealing. |

## Conditional prototype test

If interview evidence supports a comprehension problem, show volunteers a replay paused at a decision following an opponent’s riichi. Preserve what the player could see at the time. Compare the existing view with an optional explanation of available actions. Avoid implying that the system chose a losing outcome.

First ask what the player could infer about the discard at that turn. Only then reveal the wall and ask which facts became available after play. Never use the realized outcome alone to grade the choice. Record whether the question was answered, whether confidence changed and whether the participant would use the tool again. If the main need is casual browsing, reassess the value of explanatory text.

Start with observed usability sessions. If a randomized test becomes feasible, assign consenting eligible players once per account before the task. Use the first standardized scenario per account. Define success in advance as correctly identifying both the available actions and the information visible at the decision. Have a reviewer who cannot see assignment score responses against a fixed rubric.

Use all assigned accounts as the denominator. Count missing responses as unsuccessful for the primary completion measure and report missingness separately. Compare proportions with a 95% interval. Monitor abandonment, time to completion and mistaken claims about hidden tiles. Agree on the minimum useful gain and acceptable guardrail changes before sizing the test from pilot data. Revise if errors persist, stop if the explanation increases misconceptions, and defer rollout if evidence is inconclusive. This measures comprehension only.

**Status.** No participants contacted, no feature deployed and no experimental outcomes observed. The 12 interviews are for discovery and cannot establish prevalence or power an A/B test.

**Evidence in the analysis package.** See [vote_followup.csv](../../data/analysis/vote_followup.csv), [language_bands.csv](../../data/language/language_bands.csv), [validation_v2_metrics.csv](../../data/annotation/validation_v2_metrics.csv), [Player_Interviews.md](Player_Interviews.md).
