# Where do people go when farm jobs disappear?

Illinois lost about 17% of its hired farm workers between 2012 and 2022. This project follows county-to-county moves to see whether the counties that lost the most farm jobs also lost residents, and where those residents went. It combines USDA, IRS and Department of Labor records for all 102 counties in a SQLite database and answers each question with a SQL query.

**[Read the full report (PDF)](report/Final_Report.pdf)**

![Map of farm-job loss and the largest moves out of the 15 counties that lost the most farm jobs](figures/fig08_flow_job_loss.png)

## What I found

- **All 15 counties with the largest farm-job losses also lost residents.** So did 76 of the other 85, so population loss was not special to them. The size of the job loss does not predict the size of the population loss (r = -0.08).
- **Most movers went to metro counties.** Of the moves with a known destination from those 15 counties, 65% went to Illinois metros and 29% to metros in other states.
- **Rural counties are different.** The seven nonmetro counties in that group sent 50% of their movers to a neighboring rural county. The eight metro counties sent 2%.
- **More farmland means more moves to rural neighbors:** 1% of movers in the quarter of counties with the least farmland, rising to 23% in the quarter with the most.
- **Certified H-2A (temporary farm visa) workers rose from 1,904 in 2017 to 4,393 in 2022.** The growth is only loosely tied to where local farm jobs fell.

These are patterns that occur together. They do not show that farm-job loss caused anyone to move.

## Run it

The database, queries and tests need only Python 3.9 or newer.

```bash
python scripts/build_db.py          # builds farm_migration.db from data/raw
python scripts/run_queries.py       # prints every answer and saves it to results/
python -m unittest discover tests   # checks the data and the published numbers
```

To rerun the original pandas analysis and maps, run `pip install -r requirements.txt`, then the notebooks in order.

## The SQL

| Query | Question |
|---|---|
| [01](sql/queries/01_farm_jobs_by_year.sql) | How many hired farm workers were there in each census year? |
| [02](sql/queries/02_largest_job_losses.sql) | Which 15 counties lost the most, and did they lose residents? |
| [03](sql/queries/03_job_loss_vs_migration.sql) | Is population loss special to those counties? |
| [04](sql/queries/04_where_movers_went.sql) | Where did movers go? |
| [05](sql/queries/05_top_destination.sql) | What was each county's biggest single destination? |
| [06](sql/queries/06_farmland_quartiles.sql) | Do counties with more farmland send more movers to rural neighbors? |
| [07](sql/queries/07_h2a_growth.sql) | Where did H-2A demand grow? |
| [08](sql/queries/08_correlations.sql) | How closely do these measures move together? |
| [09](sql/queries/09_data_gaps.sql) | What is missing from the data? |

[`schema.sql`](sql/schema.sql) defines six tables joined on county FIPS code. [`views.sql`](sql/views.sql) holds the shared definitions, such as "top 15 job-loss county" and the five destination types.

## Data

| Source | Used for | Years |
|---|---|---|
| USDA Census of Agriculture | hired workers, farmland acres | 2007, 2012, 2017, 2022 |
| IRS county-to-county migration | moves between counties, counted in tax returns (about one per household) | 2010-11, 2012-13, 2015-16 to 2023-24 |
| Department of Labor H-2A records | certified workers by worksite county | 2017 to 2024 |
| USDA Rural-Urban Continuum Codes | metro or nonmetro | 2023 |
| Census county boundaries | maps, neighboring counties | 2020 |

`data/raw` holds the Illinois rows only, cut from the national files by [`extract_raw.py`](scripts/extract_raw.py). Employer names and addresses in the H-2A records are left out.

## Limits

- **The IRS hides small flows.** About 23% of moves have no named destination, so every share describes named moves only. Small rural counties are affected most.
- **The IRS counts tax filers, not farmworkers.** The data cannot say whether the people who moved had worked on farms.
- **Two IRS year-pairs are missing** (2013-14 and 2014-15).
- **The farm census runs every five years,** so changes between those years are not visible.
- **H-2A numbers are approved requests,** not workers who arrived.
- **For 21 very small county-years, the IRS total leaves out out-of-state moves.** The published value is kept. Correcting it does not change which counties lost residents.

## About the report

The [report](report/Final_Report.pdf) was written for a transportation and urban mobility course at the University of Chicago. This is a corrected copy. The list of neighboring counties was rebuilt from Census boundaries, which changed a few shares in Section 4.4 and the conclusion, along with Figures 2, 3 and A3. The largest change was from 51.5% to 49.6%, and the conclusions are the same.

The report's farmland quartiles cover the 100 counties with farm-job data in both 2012 and 2022. Query 06 covers all 102, so its lowest quartile reads 1.2% instead of 1.1%.
