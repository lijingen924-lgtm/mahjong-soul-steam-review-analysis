-- One row per September global review. Retain unmatched reviews for coverage checks.
SELECT a.lang, a.band, a.total_min-a.at_min AS prior,
       strftime('%Y-%m',a.created_utc,'unixepoch') AS month,
       1-f.baseline_vote AS negative, f.later_vote IS NOT NULL AS matched,
       f.delta_min>0 AS increase, f.recent_min>0 AS recent,
       b.lang<>a.lang AS language_changed
FROM segments a JOIN followup f USING(app_id,review_id)
LEFT JOIN observation b ON b.app_id=a.app_id AND b.review_id=a.review_id AND b.wave='dec26'
WHERE a.wave='sep26' AND a.app_id=2739990
ORDER BY a.review_id
