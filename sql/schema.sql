-- Illinois farm jobs, migration and H-2A demand (SQLite)
-- One row per real-world thing; everything joins on the five-digit county FIPS code.

PRAGMA foreign_keys = ON;

-- All U.S. counties, so out-of-state destinations can be classified too.
CREATE TABLE county (
    fips      TEXT PRIMARY KEY CHECK (length(fips) = 5),
    name      TEXT NOT NULL,
    state     TEXT NOT NULL,
    rucc_2023 INTEGER CHECK (rucc_2023 BETWEEN 1 AND 9),
    -- USDA codes 1-3 are metro. NULL when the county has no 2023 code.
    is_metro  INTEGER GENERATED ALWAYS AS (rucc_2023 <= 3) STORED
);

-- Illinois counties that share a border (both directions stored).
CREATE TABLE county_neighbor (
    fips_a TEXT NOT NULL REFERENCES county (fips),
    fips_b TEXT NOT NULL REFERENCES county (fips),
    PRIMARY KEY (fips_a, fips_b),
    CHECK (fips_a <> fips_b)
) WITHOUT ROWID;

-- USDA Census of Agriculture. NULL = value withheld by USDA, not zero.
CREATE TABLE ag_census (
    fips           TEXT NOT NULL REFERENCES county (fips),
    year           INTEGER NOT NULL CHECK (year IN (2007, 2012, 2017, 2022)),
    hired_workers  INTEGER CHECK (hired_workers >= 0),
    farmland_acres INTEGER CHECK (farmland_acres >= 0),
    PRIMARY KEY (fips, year)
) WITHOUT ROWID;

-- IRS county totals. year = the first year of the pair (2021 = moved 2021 to 2022).
-- Returns approximate households; people = exemptions claimed.
CREATE TABLE migration_total (
    fips        TEXT NOT NULL REFERENCES county (fips),
    year        INTEGER NOT NULL,
    out_returns INTEGER NOT NULL,
    out_people  INTEGER NOT NULL,
    in_returns  INTEGER NOT NULL,
    in_people   INTEGER NOT NULL,
    PRIMARY KEY (fips, year)
) WITHOUT ROWID;

-- IRS moves out of each Illinois county.
-- bucket: 'named' has a destination county; the other two are small flows the IRS lumps together.
CREATE TABLE migration_flow (
    flow_id     INTEGER PRIMARY KEY,
    year        INTEGER NOT NULL,
    origin_fips TEXT NOT NULL REFERENCES county (fips),
    dest_fips   TEXT REFERENCES county (fips),
    bucket      TEXT NOT NULL CHECK (bucket IN ('named', 'other_same_state', 'other_diff_state')),
    returns     INTEGER CHECK (returns >= 0),   -- NULL = suppressed by the IRS
    people      INTEGER CHECK (people >= 0),
    CHECK ((bucket = 'named') = (dest_fips IS NOT NULL)),
    CHECK (origin_fips <> dest_fips)
);
CREATE UNIQUE INDEX ux_flow_named ON migration_flow (origin_fips, dest_fips, year) WHERE bucket = 'named';
CREATE INDEX ix_flow_dest ON migration_flow (dest_fips);

-- Certified H-2A cases with an Illinois worksite county.
CREATE TABLE h2a_case (
    h2a_id            INTEGER PRIMARY KEY,
    case_number       TEXT NOT NULL,
    year              INTEGER NOT NULL,
    fips              TEXT NOT NULL REFERENCES county (fips),
    workers_certified INTEGER NOT NULL CHECK (workers_certified >= 0),
    UNIQUE (case_number, year)
);
CREATE INDEX ix_h2a_county_year ON h2a_case (fips, year);
