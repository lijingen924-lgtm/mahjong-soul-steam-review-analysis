-- September negative reviews only. Keep missing December outcomes visible.
WITH paired AS (
 SELECT CASE WHEN later_vote IS NULL THEN 'unmatched'
             WHEN delta_min IS NULL OR delta_min<0 THEN 'invalid'
             WHEN delta_min=0 THEN 'no increase'
             WHEN delta_min<600 THEN '1-599 minutes'
             ELSE '600+ minutes' END AS change_band,
        later_vote, recent_min
 FROM followup WHERE app_id=2739990 AND baseline_vote=0
)
SELECT change_band,COUNT(*) AS reviews,COUNT(later_vote) AS matched,
       SUM(CASE WHEN later_vote=0 THEN 1 ELSE 0 END) AS negative_dec,
       SUM(CASE WHEN later_vote=1 THEN 1 ELSE 0 END) AS positive_dec,
       SUM(CASE WHEN later_vote=0 AND recent_min>0 THEN 1 ELSE 0 END) AS negative_recent
FROM paired GROUP BY change_band ORDER BY change_band;
