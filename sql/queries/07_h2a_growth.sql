-- Did certified H-2A demand grow where farmland is concentrated or where farm jobs fell?
WITH county_group AS (
    SELECT fips, 1 AS sort, 'All counties' AS counties FROM county WHERE state = 'IL'
    UNION ALL
    SELECT fips, 2, 'Top 15 farmland counties' FROM v_farmland WHERE acre_rank <= 15
    UNION ALL
    SELECT fips, 3, 'Top 15 job-loss counties' FROM v_job_change WHERE is_top_loss
)
SELECT g.counties,
       SUM(h.h2a_2017)                AS h2a_2017,
       SUM(h.h2a_2022)                AS h2a_2022,
       SUM(h.h2a_2022 - h.h2a_2017)   AS change,
       SUM(h.h2a_2022 > h.h2a_2017)   AS counties_that_grew
FROM county_group g
JOIN v_h2a_change h USING (fips)
GROUP BY g.sort, g.counties
ORDER BY g.sort;
