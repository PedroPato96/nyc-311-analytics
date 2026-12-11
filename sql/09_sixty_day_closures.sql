-- Health Department requests closed at almost exactly 60 days:
-- a sign of an administrative time-out, not of a 60-day fix.
SELECT
    complaint_type,
    COUNT(*)                                                             AS closed_requests,
    ROUND(100.0 * AVG(resolution_hours BETWEEN 59 * 24 AND 61 * 24), 1)  AS pct_closed_at_60_days
FROM requests
WHERE agency = 'DOHMH' AND quality_flag = 'ok'
GROUP BY complaint_type
HAVING COUNT(*) >= 2000
ORDER BY pct_closed_at_60_days DESC;
