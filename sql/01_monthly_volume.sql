-- Requests per month, with month-over-month change.
WITH m AS (
    SELECT created_month AS month, COUNT(*) AS requests
    FROM requests
    GROUP BY created_month
)
SELECT
    month,
    requests,
    ROUND(100.0 * (requests - LAG(requests) OVER (ORDER BY month))
          / LAG(requests) OVER (ORDER BY month), 1) AS mom_change_pct
FROM m
ORDER BY month;
