"""Build farm_migration.db from data/raw. Needs only the Python standard library.

    python scripts/build_db.py [output.db]

The database is rebuilt from scratch every time, so running it twice gives the same result.
"""
import csv
import re
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
SQL = ROOT / "sql"

WITHHELD = {"", "(D)", "(Z)", "(NA)", "N"}
# Misspelled worksite counties in the DOL records. Keys are letters only, upper case.
H2A_TYPOS = {"PUTMAN": "PUTNAM", "VERMILIOIN": "VERMILION", "VERMILLION": "VERMILION",
             "CARROII": "CARROLL", "CAROLL": "CARROLL",
             "WASHINGON": "WASHINGTON", "SANAGMON": "SANGAMON"}
# The 2010-11 IRS files name their columns differently.
IRS_OLD = {"State_Code_Origin": "y1_statefips", "County_Code_Origin": "y1_countyfips",
           "State_Code_Dest": "y2_statefips", "County_Code_Dest": "y2_countyfips",
           "State_Abbrv": "state", "County_Name": "label", "Return_Num": "n1", "Exmpt_Num": "n2"}


def read_csv(path, encoding="utf-8-sig"):
    with open(path, encoding=encoding, newline="") as fh:
        reader = csv.DictReader(fh)
        reader.fieldnames = [f.strip() for f in reader.fieldnames]
        yield from reader


def fips(state, county):
    return f"{int(state):02d}{int(county):03d}"


def nass_value(text):
    text = text.strip().replace(",", "")
    return None if text in WITHHELD else int(float(text))


def county_key(name):
    key = re.sub(r"[^A-Z]", "", name.upper().replace("COUNTY", ""))
    return H2A_TYPOS.get(key, key)


def load_counties(db):
    rows = [(r["FIPS"].zfill(5), r["County_Name"], r["State"], int(r["Value"]))
            for r in read_csv(RAW / "usda" / "rucc_2023.csv", "latin-1") if r["Attribute"] == "RUCC_2023"]
    db.executemany("INSERT INTO county (fips, name, state, rucc_2023) VALUES (?,?,?,?)", rows)
    pairs = [(r["fips_a"], r["fips_b"]) for r in read_csv(RAW / "boundaries" / "il_county_neighbor_pairs.csv")]
    db.executemany("INSERT INTO county_neighbor VALUES (?,?)", pairs)


def load_ag_census(db):
    values = {}
    for file, column in (("2007-2022_IL_hiredagworkers.csv", 0), ("farmland_cnty_il.csv", 1)):
        for r in read_csv(RAW / "usda" / file):
            if r["Geo Level"] == "COUNTY" and r["Domain"].strip().upper() == "TOTAL" and r["County ANSI"].strip():
                key = (fips(17, r["County ANSI"]), int(r["Year"]))
                values.setdefault(key, [None, None])[column] = nass_value(r["Value"])
    db.executemany("INSERT INTO ag_census VALUES (?,?,?,?)", [(*k, *v) for k, v in values.items()])


def irs_rows(direction):
    """Yield (year, row) with one set of column names for every file."""
    for path in sorted((RAW / "irs_migration").glob(f"county{direction}????.csv")):
        year = 2000 + int(path.stem[-4:-2])
        for r in read_csv(path, "latin-1" if year == 2010 else "utf-8-sig"):
            r = {IRS_OLD.get(k, k): v for k, v in r.items()}
            other = "y2" if direction == "outflow" else "y1"      # the end of the move outside this county
            r["label"] = r.get("label") or r[f"{other}_countyname"]
            r["state"] = r.get("state") or r[f"{other}_state"]
            yield year, r


def load_irs(db):
    totals = {}
    for direction, home, other, slot in (("outflow", "y1", "y2", 0), ("inflow", "y2", "y1", 2)):
        for year, r in irs_rows(direction):
            if int(r[f"{home}_countyfips"]) == 0:
                continue                                          # statewide rows
            # Code 97/000 is "Total Migration-US".
            if int(r[f"{other}_statefips"]) == 97 and int(r[f"{other}_countyfips"]) == 0:
                key = (fips(r[f"{home}_statefips"], r[f"{home}_countyfips"]), year)
                totals.setdefault(key, [None] * 4)[slot:slot + 2] = [int(r["n1"]), int(r["n2"])]
    db.executemany("INSERT INTO migration_total VALUES (?,?,?,?,?,?)", [(*k, *v) for k, v in totals.items()])

    known = {f for (f,) in db.execute("SELECT fips FROM county")}
    flows = []
    for year, r in irs_rows("outflow"):
        if int(r["y1_countyfips"]) == 0:
            continue
        label = r["label"].lower()
        origin, dest = fips(r["y1_statefips"], r["y1_countyfips"]), None
        if re.search(r"tot(al)? mig|non-?migrant|foreign", label):
            continue
        if "other flows" in label:
            # Regional rows ("Other flows - Midwest") are already inside "Different State", so skip them.
            if "same state" in label:
                bucket = "other_same_state"
            elif re.search(r"diff(erent)? state", label):         # 2010-11 abbreviates it
                bucket = "other_diff_state"
            else:
                continue
        elif 1 <= int(r["y2_statefips"]) <= 56:
            bucket, dest = "named", fips(r["y2_statefips"], r["y2_countyfips"])
            if dest == origin:
                continue
            if dest not in known:
                # Connecticut's old counties: USDA's 2023 codes only cover its new planning regions.
                db.execute("INSERT INTO county (fips, name, state) VALUES (?,?,?)", (dest, r["label"], r["state"]))
                known.add(dest)
        else:
            continue
        returns, people = int(r["n1"]), int(r["n2"])
        flows.append((year, origin, dest, bucket, None if returns < 0 else returns, None if people < 0 else people))
    db.executemany("INSERT INTO migration_flow (year, origin_fips, dest_fips, bucket, returns, people) "
                   "VALUES (?,?,?,?,?,?)", flows)


def load_h2a(db):
    lookup = {county_key(name): f for f, name in db.execute("SELECT fips, name FROM county WHERE state = 'IL'")}
    rows, unmatched = [], []
    for r in read_csv(RAW / "h2a" / "h2a_illinois.csv"):
        status = r["case_status"].lower()
        if (r["worksite_state"].strip().upper() not in ("IL", "ILLINOIS") or "certif" not in status
                or re.search("denied|withdrawn|reject", status)):
            continue
        workers = int(float(r["nbr_workers_certified"] or 0))
        county = lookup.get(county_key(r["worksite_county"]))
        if county:
            rows.append((r["case_number"], int(r["file_year"]), county, workers))
        else:
            unmatched.append((r["file_year"], r["worksite_county"], workers))
    db.executemany("INSERT INTO h2a_case (case_number, year, fips, workers_certified) VALUES (?,?,?,?)", rows)
    return unmatched


def build(target):
    db = sqlite3.connect(target)
    db.executescript((SQL / "schema.sql").read_text())
    with db:
        load_counties(db)
        load_ag_census(db)
        load_irs(db)
        unmatched = load_h2a(db)
    db.executescript((SQL / "views.sql").read_text())
    broken = db.execute("PRAGMA foreign_key_check").fetchall()
    if broken:
        raise SystemExit(f"Foreign key problems: {broken[:5]}")
    return db, unmatched


def main():
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "farm_migration.db"
    target.unlink(missing_ok=True)
    db, unmatched = build(target)
    for (table,) in db.execute("SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name").fetchall():
        print(f"{table:18s}{db.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]:>8,}")
    blank = [u for u in unmatched if not u[1].strip()]
    if blank:
        print(f"H-2A cases skipped, no county recorded: {len(blank)} ({blank[0][0]}-{blank[-1][0]})")
    for year, county, workers in (u for u in unmatched if u[1].strip()):
        print(f"H-2A case skipped, no usable county: {year} '{county}' ({workers} workers)")
    db.close()
    print(f"Built {target}")


if __name__ == "__main__":
    main()
