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
 body TEXT, recommended INTEGER NOT NULL CHECK (recommended IN (0,1)),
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
CREATE VIEW segments AS
SELECT o.*, r.created_utc,
 CASE WHEN at_min IS NULL THEN 'unknown' WHEN at_min<600 THEN '01 <10'
 WHEN at_min<1500 THEN '02 10-<25' WHEN at_min<4500 THEN '03 25-<75'
 WHEN at_min<12000 THEN '04 75-<200' ELSE '05 200+' END AS band
FROM observation o JOIN review r USING(app_id,review_id);
CREATE VIEW followup AS
SELECT a.app_id,a.review_id,a.recommended AS baseline_vote,a.band,
 b.recommended AS later_vote,b.at_min-a.at_min AS at_shift,
 b.total_min-a.total_min AS delta_min,b.recent_min
FROM segments a LEFT JOIN observation b
 ON a.app_id=b.app_id AND a.review_id=b.review_id AND b.wave='dec26'
WHERE a.wave='sep26';
