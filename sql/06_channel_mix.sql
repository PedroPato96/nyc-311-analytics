-- How New Yorkers reach 311, and whether the channel changes the outcome.
SELECT
    channel,
    COUNT(*)                                            AS requests,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1)  AS share_pct,
    ROUND(AVG(CASE WHEN quality_flag = 'ok' THEN resolution_hours END) / 24, 1) AS avg_days_trusted
FROM requests
GROUP BY channel
ORDER BY requests DESC;
