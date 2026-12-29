-- Do counties with more farmland send more of their movers to rural neighbors?
SELECT q.quartile AS farmland_quartile,           -- 4 = most farmland
       COUNT(DISTINCT q.fips) AS counties,
       ROUND(100.0 * SUM(f.returns) FILTER (WHERE f.dest_type = 'IL rural, neighboring') / SUM(f.returns), 1) AS il_rural_neighboring_pct,
       ROUND(100.0 * SUM(f.returns) FILTER (WHERE f.dest_type = 'IL metro')              / SUM(f.returns), 1) AS il_metro_pct,
       ROUND(100.0 * SUM(f.returns) FILTER (WHERE f.dest_type = 'Out-of-state metro')    / SUM(f.returns), 1) AS out_of_state_metro_pct
FROM v_farmland q
JOIN v_named_flow f ON f.origin_fips = q.fips
GROUP BY q.quartile
ORDER BY q.quartile;
