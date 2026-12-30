-- Independently recompute the primary matched contrast from the two raw waves.
WITH pairs AS (
 SELECT s.recommended AS vote,
 CASE WHEN s.total_min=s.at_min THEN 0 WHEN s.total_min-s.at_min<600 THEN 1 ELSE 2 END AS stratum,
 CASE WHEN d.total_min>s.total_min THEN 1.0 ELSE 0.0 END AS increase
 FROM observation s JOIN observation d USING(app_id,review_id)
 WHERE s.app_id=2739990 AND s.wave='sep26' AND d.wave='dec26'
 AND s.total_min>=s.at_min AND d.total_min>=s.total_min
), cells AS (
 SELECT stratum,vote,COUNT(*) AS n,AVG(increase) AS rate
 FROM pairs GROUP BY stratum,vote
), weighted AS (
 SELECT *,1.0*SUM(n) OVER(PARTITION BY stratum)/SUM(n) OVER() AS weight
 FROM cells
)
SELECT vote,SUM(n) AS matched,SUM(weight) AS mass,100*SUM(weight*rate) AS standardized_pct
FROM weighted GROUP BY vote ORDER BY vote
