-- What was the single biggest destination for each top job-loss county?
WITH totals AS (
    SELECT origin_fips, dest_fips, dest_type, SUM(returns) AS households
    FROM v_named_flow
    GROUP BY origin_fips, dest_fips, dest_type
), ranked AS (
    SELECT *,
           RANK() OVER (PARTITION BY origin_fips ORDER BY households DESC) AS place,
           100.0 * households / SUM(households) OVER (PARTITION BY origin_fips) AS share
    FROM totals
)
SELECT j.name AS origin,
       CASE WHEN j.is_metro THEN 'metro' ELSE 'nonmetro' END AS origin_type,
       d.name AS top_destination, d.state,
       r.dest_type, r.households, ROUND(r.share, 1) AS pct_of_named_moves
FROM v_job_change j
JOIN ranked r ON r.origin_fips = j.fips AND r.place = 1
JOIN county d ON d.fips = r.dest_fips
WHERE j.is_top_loss
ORDER BY r.households DESC;
