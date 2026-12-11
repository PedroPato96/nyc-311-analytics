-- When requests arrive (0 = Monday).
SELECT created_dow AS weekday, created_hour AS hour, COUNT(*) AS requests
FROM requests
GROUP BY created_dow, created_hour
ORDER BY weekday, hour;
