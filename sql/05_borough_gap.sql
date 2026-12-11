-- Same problem, different borough: how much does the median resolution time vary?
-- Compares each borough with the citywide median for that problem.
WITH ranked AS (
    SELECT complaint_type, borough, resolution_hours,
           ROW_NUMBER() OVER (PARTITION BY complaint_type, borough ORDER BY resolution_hours) AS rn,
           COUNT(*)     OVER (PARTITION BY complaint_type, borough)                           AS n
    FROM requests
    WHERE quality_flag = 'ok' AND borough IS NOT NULL
),
by_borough AS (
    SELECT complaint_type, borough, MAX(n) AS n,
           MAX(CASE WHEN rn = (n + 1) / 2 THEN resolution_hours END) AS median_hours
    FROM ranked
    GROUP BY complaint_type, borough
    HAVING MAX(n) >= 500
),
spread AS (
    SELECT complaint_type,
           COUNT(*)                         AS boroughs,
           MIN(median_hours)                AS fastest_hours,
           MAX(median_hours)                AS slowest_hours
    FROM by_borough
    GROUP BY complaint_type
    HAVING COUNT(*) = 5
)
SELECT
    s.complaint_type,
    ROUND(s.fastest_hours, 1)                       AS fastest_borough_median_h,
    ROUND(s.slowest_hours, 1)                       AS slowest_borough_median_h,
    ROUND(s.slowest_hours / NULLIF(s.fastest_hours, 0), 1) AS slowest_vs_fastest,
    (SELECT borough FROM by_borough b WHERE b.complaint_type = s.complaint_type
      ORDER BY median_hours DESC LIMIT 1)          AS slowest_borough,
    (SELECT borough FROM by_borough b WHERE b.complaint_type = s.complaint_type
      ORDER BY median_hours ASC LIMIT 1)           AS fastest_borough
FROM spread s
WHERE s.fastest_hours >= 1
ORDER BY slowest_vs_fastest DESC
LIMIT 15;
