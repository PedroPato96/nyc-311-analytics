-- Does the channel make a request faster, or just carry easier problems?
-- Compares channels inside the same problem type (the three biggest problems).
SELECT
    complaint_type,
    channel,
    COUNT(*)                         AS closed_requests,
    ROUND(AVG(resolution_hours), 1)  AS avg_hours
FROM requests
WHERE quality_flag = 'ok'
  AND channel IN ('ONLINE', 'PHONE', 'MOBILE')
  AND complaint_type IN ('Illegal Parking', 'Noise - Residential', 'Heat/Hot Water')
GROUP BY complaint_type, channel
ORDER BY complaint_type, avg_hours;
