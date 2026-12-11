-- What fills the Saturday 10 pm - midnight peak?
SELECT
    complaint_type,
    COUNT(*)                                           AS requests,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS share_pct
FROM requests
WHERE created_dow = 5 AND created_hour >= 22
GROUP BY complaint_type
ORDER BY requests DESC
LIMIT 8;
