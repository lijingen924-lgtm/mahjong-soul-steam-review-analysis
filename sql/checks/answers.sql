-- 1. Count matched critics and their December outcomes.
WITH totals AS (
 SELECT SUM(reviews) AS baseline, SUM(matched) AS paired,
        SUM(CASE WHEN change_band IN ('1-599 minutes','600+ minutes') THEN matched ELSE 0 END) AS added,
        SUM(CASE WHEN change_band IN ('1-599 minutes','600+ minutes') THEN negative_dec ELSE 0 END) AS still_negative
 FROM votes
)
SELECT baseline, paired, added, still_negative, ROUND(100.0 * added / paired, 2) AS added_pct
FROM totals;

-- 2. Compute differences from counts. Do not average band rates.
WITH by_band AS (
 SELECT band, lang, n, added,
        1.0 * SUM(n) OVER (PARTITION BY band) / SUM(n) OVER () AS weight
 FROM languages
), rates AS (
 SELECT lang, 1.0 * SUM(added) / SUM(n) AS raw_rate,
        SUM(weight * added / n) AS adjusted_rate
 FROM by_band GROUP BY lang
)
SELECT ROUND(100*(k.raw_rate-e.raw_rate),2) AS raw_pp,
       ROUND(100*(k.adjusted_rate-e.adjusted_rate),2) AS balanced_pp
FROM rates k CROSS JOIN rates e WHERE k.lang='koreana' AND e.lang='english';

-- 3. Use only clear judgments under the frozen broad rule.
SELECT tp, fp, fn, tn, ROUND(100.0*tp/(tp+fp),2) AS precision_pct,
       ROUND(100.0*tp/(tp+fn),2) AS recall_pct
FROM labels WHERE scenario='clear' AND screen='broad';

-- 4. Compare the baseline votes at a common distribution of prior activity.
WITH strata AS (
 SELECT baseline_vote, matched, increased,
        1.0*SUM(matched) OVER (PARTITION BY prior_band)/SUM(matched) OVER () AS weight
 FROM prior
), rates AS (
 SELECT baseline_vote, 1.0*SUM(increased)/SUM(matched) AS raw_rate,
        SUM(weight*increased/matched) AS std_rate
 FROM strata GROUP BY baseline_vote
)
SELECT ROUND(100*(n.raw_rate-p.raw_rate),2) AS raw_pp,
       ROUND(100*(n.std_rate-p.std_rate),2) AS standardized_pp
FROM rates n CROSS JOIN rates p WHERE n.baseline_vote=0 AND p.baseline_vote=1;
