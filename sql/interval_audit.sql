-- Baseline vote and at-review minutes come only from September.
SELECT a.review_id, a.recommended AS vote,
 a.total_min - a.at_min AS prior,
 b.total_min - a.total_min AS follow,
 b.total_min - a.at_min AS cumulative,
 b.total_min - b.at_min AS revised,
 b.recent_min AS recent, b.recommended AS later_vote,
 b.at_min <> a.at_min AS shifted
FROM observation a LEFT JOIN observation b
 ON a.app_id=b.app_id AND a.review_id=b.review_id AND b.wave='dec26'
WHERE a.wave='sep26' AND a.app_id=2739990
ORDER BY a.review_id;
