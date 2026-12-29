-- Which 15 counties lost the most hired farm workers from 2012 to 2022, and did they also lose residents?
SELECT j.name AS county,
       CASE WHEN j.is_metro THEN 'metro' ELSE 'nonmetro' END AS county_type,
       j.workers_2012, j.workers_2022, j.change,
       ROUND(j.pct_change, 1)         AS pct_change,
       ROUND(m.mean_net_returns)      AS net_households_per_year,
       ROUND(m.net_pct_of_outflow, 1) AS net_pct_of_outflow
FROM v_job_change j
JOIN v_net_migration m USING (fips)
WHERE j.is_top_loss
ORDER BY j.change;
