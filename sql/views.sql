-- Definitions shared by the analysis queries, so each rule is written once.

-- Change in hired farm workers, 2012 to 2022. Counties withheld in either year drop out.
CREATE VIEW v_job_change AS
SELECT c.fips, c.name, c.is_metro,
       a.hired_workers AS workers_2012,
       b.hired_workers AS workers_2022,
       b.hired_workers - a.hired_workers AS change,
       100.0 * (b.hired_workers - a.hired_workers) / a.hired_workers AS pct_change,
       -- The report's focus group: the 15 largest absolute losses.
       ROW_NUMBER() OVER (ORDER BY b.hired_workers - a.hired_workers, c.fips) <= 15 AS is_top_loss
FROM county c
JOIN ag_census a ON a.fips = c.fips AND a.year = 2012
JOIN ag_census b ON b.fips = c.fips AND b.year = 2022
WHERE a.hired_workers IS NOT NULL AND b.hired_workers IS NOT NULL;

-- IRS net migration over the year-pairs inside 2012-2022.
CREATE VIEW v_net_migration AS
SELECT fips,
       AVG(in_returns - out_returns) AS mean_net_returns,
       100.0 * (SUM(in_returns) - SUM(out_returns)) / SUM(out_returns) AS net_pct_of_outflow
FROM migration_total
WHERE year BETWEEN 2012 AND 2021
GROUP BY fips;

-- Farmland quartiles of the 102 counties by 2022 acres. PERCENT_RANK puts the
-- cut points where pandas.qcut does (NTILE would size the groups differently).
CREATE VIEW v_farmland AS
SELECT fips, acres, share_pct, acre_rank,
       CASE WHEN pr <= 0.25 THEN 1 WHEN pr <= 0.50 THEN 2 WHEN pr <= 0.75 THEN 3 ELSE 4 END AS quartile
FROM (
    SELECT fips,
           farmland_acres AS acres,
           100.0 * farmland_acres / SUM(farmland_acres) OVER () AS share_pct,
           ROW_NUMBER() OVER (ORDER BY farmland_acres DESC, fips) AS acre_rank,
           PERCENT_RANK() OVER (ORDER BY farmland_acres) AS pr
    FROM ag_census
    WHERE year = 2022 AND farmland_acres IS NOT NULL
);

-- Named moves inside 2012-2022, each given one of five destination types.
-- Destinations with no 2023 metro code (old Connecticut counties) are left out.
CREATE VIEW v_named_flow AS
SELECT f.year, f.origin_fips, f.dest_fips, f.returns,
       CASE WHEN d.state = 'IL' AND d.is_metro THEN 'IL metro'
            WHEN d.state = 'IL' AND n.fips_a IS NOT NULL THEN 'IL rural, neighboring'
            WHEN d.state = 'IL' THEN 'IL rural, not neighboring'
            WHEN d.is_metro THEN 'Out-of-state metro'
            ELSE 'Out-of-state rural'
       END AS dest_type
FROM migration_flow f
JOIN county d ON d.fips = f.dest_fips
LEFT JOIN county_neighbor n ON n.fips_a = f.origin_fips AND n.fips_b = f.dest_fips
WHERE f.bucket = 'named' AND f.returns IS NOT NULL AND d.is_metro IS NOT NULL
  AND f.year BETWEEN 2012 AND 2021;

-- H-2A workers by county for the two comparison years; no cases counts as zero.
CREATE VIEW v_h2a_change AS
SELECT c.fips,
       COALESCE(SUM(h.workers_certified) FILTER (WHERE h.year = 2017), 0) AS h2a_2017,
       COALESCE(SUM(h.workers_certified) FILTER (WHERE h.year = 2022), 0) AS h2a_2022
FROM county c
LEFT JOIN h2a_case h ON h.fips = c.fips
WHERE c.state = 'IL'
GROUP BY c.fips;
