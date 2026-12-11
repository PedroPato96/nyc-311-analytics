-- Heat/Hot Water requests by month: the heating season drives a large part of 311 volume.
SELECT
    created_month                                       AS month,
    SUM(complaint_type = 'Heat/Hot Water')              AS heat_requests,
    COUNT(*)                                            AS all_requests,
    ROUND(100.0 * AVG(complaint_type = 'Heat/Hot Water'), 1) AS heat_share_pct
FROM requests
GROUP BY created_month
ORDER BY month;
