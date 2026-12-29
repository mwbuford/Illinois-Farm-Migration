-- How many hired farm workers did Illinois have in each census year?
SELECT year,
       COUNT(hired_workers)                AS counties_reporting,
       SUM(hired_workers)                  AS hired_workers,
       SUM(hired_workers) - LAG(SUM(hired_workers)) OVER (ORDER BY year) AS change_from_last_census,
       ROUND(SUM(farmland_acres) / 1e6, 1) AS farmland_million_acres
FROM ag_census
GROUP BY year
ORDER BY year;
