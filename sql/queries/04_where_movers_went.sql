-- Where did movers go, for each group of origin counties?
WITH origin_group AS (
    SELECT fips, 1 AS sort, 'Top 15 job-loss counties' AS origins FROM v_job_change WHERE is_top_loss
    UNION ALL
    SELECT fips, 2, '  of which metro'    FROM v_job_change WHERE is_top_loss AND is_metro
    UNION ALL
    SELECT fips, 3, '  of which nonmetro' FROM v_job_change WHERE is_top_loss AND NOT is_metro
    UNION ALL
    SELECT fips, 4, 'Other counties' FROM county
    WHERE state = 'IL' AND fips NOT IN (SELECT fips FROM v_job_change WHERE is_top_loss)
    UNION ALL
    SELECT fips, 5, 'Top 15 farmland counties' FROM v_farmland WHERE acre_rank <= 15
)
SELECT g.origins,
       COUNT(DISTINCT g.fips) AS counties,
       SUM(f.returns)         AS households,
       ROUND(100.0 * SUM(f.returns) FILTER (WHERE f.dest_type = 'IL metro')                  / SUM(f.returns), 1) AS il_metro_pct,
       ROUND(100.0 * SUM(f.returns) FILTER (WHERE f.dest_type = 'IL rural, neighboring')     / SUM(f.returns), 1) AS il_rural_neighboring_pct,
       ROUND(100.0 * SUM(f.returns) FILTER (WHERE f.dest_type = 'IL rural, not neighboring') / SUM(f.returns), 1) AS il_rural_other_pct,
       ROUND(100.0 * SUM(f.returns) FILTER (WHERE f.dest_type = 'Out-of-state metro')        / SUM(f.returns), 1) AS out_of_state_metro_pct,
       ROUND(100.0 * SUM(f.returns) FILTER (WHERE f.dest_type = 'Out-of-state rural')        / SUM(f.returns), 1) AS out_of_state_rural_pct
FROM origin_group g
JOIN v_named_flow f ON f.origin_fips = g.fips
GROUP BY g.sort, g.origins
ORDER BY g.sort;
