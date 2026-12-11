-- Median and 90th-percentile resolution time by agency (trusted rows only).
WITH ok AS (
    SELECT agency, resolution_hours
    FROM requests
    WHERE quality_flag = 'ok'
),
ranked AS (
    SELECT agency, resolution_hours,
           ROW_NUMBER() OVER (PARTITION BY agency ORDER BY resolution_hours) AS rn,
           COUNT(*)     OVER (PARTITION BY agency)                           AS n
    FROM ok
)
SELECT
    agency,
    MAX(n)                                                                    AS closed_requests,
    ROUND(MAX(CASE WHEN rn = (n + 1) / 2         THEN resolution_hours END), 1) AS median_hours,
    ROUND(MAX(CASE WHEN rn = (9 * n + 9) / 10    THEN resolution_hours END), 1) AS p90_hours
FROM ranked
GROUP BY agency
HAVING MAX(n) >= 1000
ORDER BY median_hours DESC;
