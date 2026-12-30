-- One September global-edition review per key, including unmatched records.
-- Denominators differ for baseline recommendations and later activity.
WITH base AS (
 SELECT app_id, review_id, recommended, band, lang, created_utc, at_min,
        COUNT(*) OVER (PARTITION BY lang) AS language_n
 FROM segments WHERE app_id=2739990 AND wave='sep26'
), linked AS (
 SELECT a.band, a.recommended, a.at_min,
        strftime('%Y-%m',a.created_utc,'unixepoch') AS month,
        CASE WHEN a.language_n>=50 THEN a.lang ELSE 'other' END AS language_group,
        f.delta_min
 FROM base a LEFT JOIN followup f USING (app_id,review_id)
)
SELECT band, month, language_group, recommended, at_min,
       COUNT(*) AS reviews, COUNT(delta_min) AS matched,
       SUM(CASE WHEN recommended=0 AND delta_min>0 THEN 1 ELSE 0 END) AS active_critics,
       SUM(CASE WHEN recommended=0 AND delta_min>=600 THEN 1 ELSE 0 END) AS critics_10h
FROM linked
GROUP BY band, month, language_group, recommended, at_min
ORDER BY band, month, language_group, recommended, at_min;
