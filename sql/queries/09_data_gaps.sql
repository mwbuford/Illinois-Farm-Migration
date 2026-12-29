-- What is missing from the data behind these results?
SELECT 'Hired-worker values withheld by USDA (county-years)' AS gap,
       SUM(hired_workers IS NULL) AS missing, COUNT(*) AS total,
       ROUND(100.0 * SUM(hired_workers IS NULL) / COUNT(*), 1) AS pct
FROM ag_census
UNION ALL
SELECT 'Households in IRS "other flows", 2012-2022 (no destination)',
       SUM(returns) FILTER (WHERE bucket <> 'named'), SUM(returns),
       ROUND(100.0 * SUM(returns) FILTER (WHERE bucket <> 'named') / SUM(returns), 1)
FROM migration_flow WHERE year BETWEEN 2012 AND 2021
UNION ALL
SELECT 'Households to Connecticut counties with no metro code',
       SUM(f.returns) FILTER (WHERE d.is_metro IS NULL), SUM(f.returns),
       ROUND(100.0 * SUM(f.returns) FILTER (WHERE d.is_metro IS NULL) / SUM(f.returns), 1)
FROM migration_flow f JOIN county d ON d.fips = f.dest_fips WHERE f.year BETWEEN 2012 AND 2021;
