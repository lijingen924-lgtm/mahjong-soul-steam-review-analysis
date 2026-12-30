-- Use an empty schema. Load the two private TSV files as directed below.
SET time_zone='+00:00';
-- Run only in a fresh, private database. Compatible subset for SQLite and MySQL 8.
CREATE TABLE app (
 app_id INTEGER PRIMARY KEY, edition VARCHAR(40) NOT NULL UNIQUE
);
CREATE TABLE review (
 app_id INTEGER NOT NULL, review_id BIGINT NOT NULL, created_utc BIGINT NOT NULL,
 PRIMARY KEY(app_id, review_id), FOREIGN KEY(app_id) REFERENCES app(app_id)
);
-- Review text, vote, language and even playtime_at_review can change.
CREATE TABLE observation (
 app_id INTEGER NOT NULL, review_id BIGINT NOT NULL, wave VARCHAR(12) NOT NULL,
 fetched_utc VARCHAR(40), updated_utc BIGINT, lang VARCHAR(40) NOT NULL,
 body LONGTEXT, recommended INTEGER NOT NULL CHECK (recommended IN (0,1)),
 at_min INTEGER CHECK(at_min>=0), total_min INTEGER CHECK(total_min>=0),
 recent_min INTEGER CHECK(recent_min>=0), last_play BIGINT,
 helpful INTEGER NOT NULL CHECK(helpful>=0), funny INTEGER NOT NULL CHECK(funny>=0),
 replies INTEGER NOT NULL CHECK(replies>=0),
 PRIMARY KEY(app_id,review_id,wave),
 FOREIGN KEY(app_id,review_id) REFERENCES review(app_id,review_id)
);
CREATE TABLE annotation (
 app_id INTEGER NOT NULL, review_id BIGINT NOT NULL, wave VARCHAR(12) NOT NULL,
 reviewer VARCHAR(40) NOT NULL, rubric VARCHAR(24) NOT NULL,
 label VARCHAR(12) NOT NULL CHECK(label IN ('yes','no','uncertain')),
 PRIMARY KEY(app_id,review_id,wave,reviewer,rubric),
 FOREIGN KEY(app_id,review_id,wave) REFERENCES observation(app_id,review_id,wave)
);
CREATE SQL SECURITY INVOKER VIEW segments AS
SELECT o.*, r.created_utc,
 CASE WHEN at_min IS NULL THEN 'unknown' WHEN at_min<600 THEN '01 <10'
 WHEN at_min<1500 THEN '02 10-<25' WHEN at_min<4500 THEN '03 25-<75'
 WHEN at_min<12000 THEN '04 75-<200' ELSE '05 200+' END AS band
FROM observation o JOIN review r USING(app_id,review_id);
CREATE SQL SECURITY INVOKER VIEW followup AS
SELECT a.app_id,a.review_id,a.recommended AS baseline_vote,a.band,
 b.recommended AS later_vote,b.at_min-a.at_min AS at_shift,
 b.total_min-a.total_min AS delta_min,b.recent_min
FROM segments a LEFT JOIN observation b
 ON a.app_id=b.app_id AND a.review_id=b.review_id AND b.wave='dec26'
WHERE a.wave='sep26';

INSERT INTO app VALUES (1329410,'Chinese edition'),(2739990,'Global edition');
-- Load review.tsv then observation.tsv using the session's permitted import directory.
-- LOAD DATA INFILE '/path/review.tsv' INTO TABLE review CHARACTER SET utf8mb4 IGNORE 1 LINES;
-- LOAD DATA INFILE '/path/observation.tsv' INTO TABLE observation CHARACTER SET utf8mb4 IGNORE 1 LINES;
-- overview
SELECT app_id,wave,COUNT(*) AS n,SUM(recommended) AS positive,
 ROUND(100.0000000000*AVG(recommended),2) AS pct,
 SUM(CASE WHEN at_min IS NULL THEN 1 ELSE 0 END) AS missing_at,
 SUM(CASE WHEN total_min IS NULL THEN 1 ELSE 0 END) AS missing_total,
 SUM(CASE WHEN total_min<at_min THEN 1 ELSE 0 END) AS reversed_minutes,
 SUM(CASE WHEN recent_min IS NULL THEN 1 ELSE 0 END) AS missing_recent,
 SUM(CASE WHEN body IS NULL OR TRIM(body)='' THEN 1 ELSE 0 END) AS empty_or_space_only,
 SUM(CASE WHEN updated_utc>created_utc THEN 1 WHEN updated_utc IS NOT NULL THEN 0 END) AS edited
FROM segments GROUP BY app_id,wave ORDER BY app_id,wave;
-- bands
SELECT app_id,wave,band,COUNT(*) AS n,SUM(recommended) AS positive,
 ROUND(100.0000000000*AVG(recommended),2) AS pct
FROM segments GROUP BY app_id,wave,band ORDER BY app_id,wave,band;
-- heatmap
WITH cells AS (
 SELECT app_id,wave,lang,band,COUNT(*) AS n,SUM(recommended) AS positive
 FROM segments GROUP BY app_id,wave,lang,band
), totals AS (
 SELECT cells.*,SUM(n) OVER(PARTITION BY app_id,wave,lang) AS lang_n FROM cells
)
SELECT *,ROUND(100.0000000000*positive/n,2) AS pct FROM totals
WHERE lang_n>=50 AND n>=20 ORDER BY app_id,wave,lang,band;
-- monthly
WITH m AS (
 SELECT app_id,wave,DATE_FORMAT(FROM_UNIXTIME(created_utc),'%Y-%m') AS ym,
 COUNT(*) AS n, SUM(recommended) AS positive,100.0000000000*AVG(recommended) AS pct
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
 ROUND(100.0000000000*AVG(CASE WHEN delta_min>0 THEN 1.0 WHEN delta_min=0 THEN 0.0 END),2) AS increase_pct,
 ROUND(100.0000000000*AVG(CASE WHEN recent_min>0 THEN 1.0 WHEN recent_min=0 THEN 0.0 END),2) AS active_pct
FROM followup GROUP BY baseline_vote ORDER BY baseline_vote;
