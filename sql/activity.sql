-- One row per September global-edition review. Never use December values for grouping.
WITH cohort AS (
 SELECT f.app_id, f.review_id, f.baseline_vote, f.band, f.delta_min,
        f.recent_min, f.later_vote, f.at_shift,
        a.total_min - a.at_min AS prior_min
 FROM followup AS f JOIN observation AS a
   ON a.app_id=f.app_id AND a.review_id=f.review_id AND a.wave='sep26'
 WHERE f.app_id=2739990
)
SELECT *,
 CASE WHEN prior_min IS NULL OR prior_min<0 THEN 'unknown'
      WHEN prior_min=0 THEN 'A zero'
      WHEN prior_min<600 THEN 'B 1-599'
      ELSE 'C 600+' END AS prior_band,
 CASE WHEN delta_min>=0 THEN CAST(delta_min>0 AS INTEGER) END AS increased,
 CASE WHEN delta_min>=0 THEN CAST(delta_min>=600 AS INTEGER) END AS extra_10h,
 CASE WHEN recent_min>=0 THEN CAST(recent_min>0 AS INTEGER) END AS recent_active
FROM cohort
ORDER BY review_id
