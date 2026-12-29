-- How closely do the county measures move together? (Pearson r, written out in SQL)
WITH pairs AS (
    SELECT 'job change % vs net migration %' AS comparison, j.pct_change AS x, m.net_pct_of_outflow AS y
    FROM v_job_change j JOIN v_net_migration m USING (fips)
    UNION ALL
    SELECT 'H-2A workers 2022 vs farmland share', h.h2a_2022, q.share_pct
    FROM v_h2a_change h JOIN v_farmland q USING (fips) JOIN v_job_change USING (fips)
    UNION ALL
    SELECT 'H-2A change vs net migration %', h.h2a_2022 - h.h2a_2017, m.net_pct_of_outflow
    FROM v_h2a_change h JOIN v_net_migration m USING (fips) JOIN v_job_change USING (fips)
), centered AS (
    SELECT comparison,
           x - AVG(x) OVER (PARTITION BY comparison) AS dx,
           y - AVG(y) OVER (PARTITION BY comparison) AS dy
    FROM pairs
)
SELECT comparison,
       COUNT(*) AS counties,
       ROUND(SUM(dx * dy) / SQRT(SUM(dx * dx) * SUM(dy * dy)), 2) AS pearson_r
FROM centered
GROUP BY comparison
ORDER BY ABS(SUM(dx * dy) / SQRT(SUM(dx * dx) * SUM(dy * dy))) DESC;
