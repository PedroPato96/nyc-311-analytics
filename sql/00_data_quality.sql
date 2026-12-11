-- How much of the data can be trusted for resolution-time analysis?
SELECT
    quality_flag,
    COUNT(*)                                          AS requests,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct
FROM requests
GROUP BY quality_flag
ORDER BY requests DESC;
