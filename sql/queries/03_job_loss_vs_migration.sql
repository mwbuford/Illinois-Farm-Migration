-- Is population loss special to the counties that lost the most farm jobs?
-- SQLite has no MEDIAN, so the middle row(s) of each group are averaged.
WITH ranked AS (
    SELECT j.is_top_loss, m.net_pct_of_outflow, m.mean_net_returns,
           ROW_NUMBER() OVER (PARTITION BY j.is_top_loss ORDER BY m.net_pct_of_outflow) AS rn,
           COUNT(*)     OVER (PARTITION BY j.is_top_loss)                               AS n
    FROM v_job_change j
    JOIN v_net_migration m USING (fips)
)
SELECT CASE WHEN is_top_loss THEN 'top 15 job-loss counties' ELSE 'other counties' END AS county_group,
       n                          AS counties,
       SUM(mean_net_returns < 0)  AS losing_residents,
       ROUND(AVG(net_pct_of_outflow) FILTER (WHERE rn IN ((n + 1) / 2, (n + 2) / 2)), 1)
                                  AS median_net_pct_of_outflow
FROM ranked
GROUP BY is_top_loss, n
ORDER BY is_top_loss DESC;
