-- overview
SELECT app_id,wave,COUNT(*) AS n,SUM(recommended) AS positive,
 ROUND(100.0*AVG(recommended),2) AS pct,
 SUM(CASE WHEN at_min IS NULL THEN 1 ELSE 0 END) AS missing_at,
 SUM(CASE WHEN total_min IS NULL THEN 1 ELSE 0 END) AS missing_total,
 SUM(CASE WHEN total_min<at_min THEN 1 ELSE 0 END) AS reversed_minutes,
 SUM(CASE WHEN recent_min IS NULL THEN 1 ELSE 0 END) AS missing_recent,
 SUM(CASE WHEN body IS NULL OR TRIM(body)='' THEN 1 ELSE 0 END) AS empty_or_space_only,
 SUM(CASE WHEN updated_utc>created_utc THEN 1 WHEN updated_utc IS NOT NULL THEN 0 END) AS edited
FROM segments GROUP BY app_id,wave ORDER BY app_id,wave;
-- bands
SELECT app_id,wave,band,COUNT(*) AS n,SUM(recommended) AS positive,
 ROUND(100.0*AVG(recommended),2) AS pct
FROM segments GROUP BY app_id,wave,band ORDER BY app_id,wave,band;
-- heatmap
WITH cells AS (
 SELECT app_id,wave,lang,band,COUNT(*) AS n,SUM(recommended) AS positive
 FROM segments GROUP BY app_id,wave,lang,band
), totals AS (
 SELECT cells.*,SUM(n) OVER(PARTITION BY app_id,wave,lang) AS lang_n FROM cells
)
SELECT *,ROUND(100.0*positive/n,2) AS pct FROM totals
WHERE lang_n>=50 AND n>=20 ORDER BY app_id,wave,lang,band;
-- monthly
WITH m AS (
 SELECT app_id,wave,strftime('%Y-%m',created_utc,'unixepoch') AS ym,
 COUNT(*) AS n, SUM(recommended) AS positive,100.0*AVG(recommended) AS pct
 FROM segments GROUP BY app_id,wave,ym
), x AS (
 SELECT m.*,LAG(pct) OVER(PARTITION BY app_id,wave ORDER BY ym) AS prior_pct,
 CASE WHEN ym=MIN(ym) OVER(PARTITION BY app_id,wave) OR ym=MAX(ym) OVER(PARTITION BY app_id,wave)
 THEN 1 ELSE 0 END AS edge_month FROM m
)
SELECT app_id,wave,ym,n,positive,ROUND(pct,2) AS pct,edge_month,
 ROUND(pct-prior_pct,2) AS previous_observed_gap_pp FROM x ORDER BY app_id,wave,ym;
-- followup_summary
SELECT baseline_vote,COUNT(*) AS original_n,COUNT(later_vote) AS matched,
 COUNT(delta_min) AS known_delta,SUM(CASE WHEN at_shift<>0 THEN 1 ELSE 0 END) AS revised_at,
 SUM(CASE WHEN later_vote<>baseline_vote THEN 1 ELSE 0 END) AS changed_vote,
 SUM(CASE WHEN delta_min<0 THEN 1 ELSE 0 END) AS decreased,
 SUM(CASE WHEN delta_min>0 THEN 1 ELSE 0 END) AS increased,
 ROUND(100.0*AVG(CASE WHEN delta_min>0 THEN 1.0 WHEN delta_min=0 THEN 0.0 END),2) AS increase_pct,
 ROUND(100.0*AVG(CASE WHEN recent_min>0 THEN 1.0 WHEN recent_min=0 THEN 0.0 END),2) AS active_pct
FROM followup GROUP BY baseline_vote ORDER BY baseline_vote;
