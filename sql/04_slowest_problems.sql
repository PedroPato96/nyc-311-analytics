-- Problems (with at least 2,000 closed requests) that take longest to resolve.
WITH ranked AS (
    SELECT complaint_type, agency, resolution_hours,
           ROW_NUMBER() OVER (PARTITION BY complaint_type ORDER BY resolution_hours) AS rn,
           COUNT(*)     OVER (PARTITION BY complaint_type)                           AS n
    FROM requests
    WHERE quality_flag = 'ok'
)
SELECT
    complaint_type,
    MAX(agency)                                                                 AS agency,
    MAX(n)                                                                      AS closed_requests,
    ROUND(MAX(CASE WHEN rn = (n + 1) / 2 THEN resolution_hours END) / 24, 1)    AS median_days,
    ROUND(MAX(CASE WHEN rn = (9 * n + 9) / 10 THEN resolution_hours END) / 24, 1) AS p90_days
FROM ranked
GROUP BY complaint_type
HAVING MAX(n) >= 2000
ORDER BY median_days DESC
LIMIT 15;
