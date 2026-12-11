-- The 15 most common problems and their share of all requests.
SELECT
    complaint_type,
    COUNT(*)                                           AS requests,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS share_pct,
    ROUND(SUM(COUNT(*)) OVER (ORDER BY COUNT(*) DESC
          ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) * 100.0
          / SUM(COUNT(*)) OVER (), 1)                  AS cumulative_pct
FROM requests
GROUP BY complaint_type
ORDER BY requests DESC
LIMIT 15;
