"""Cut the national source files down to the Illinois rows this project uses.

You only need this to rebuild data/raw from fresh downloads. Rows and values are
copied as they are; nothing is recalculated.

    python scripts/extract_raw.py /path/to/downloads

Expected layout of the download folder:
    irs_migration/countyinflowYYYY.csv, countyoutflowYYYY.csv   (IRS SOI, national)
    h2a/h2a_illinois.csv                                        (DOL disclosure records)
    cb_2020_us_county_500k/                                     (Census county shapefile)
"""
import csv
import sys
from pathlib import Path

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"
ILLINOIS = 17

# Employer names and street addresses are left out on purpose: the analysis never uses them.
H2A_COLUMNS = ["case_number", "case_status", "file_year", "worksite_state",
               "worksite_county", "nbr_workers_certified"]


def extract_irs(src: Path) -> None:
    for path in sorted(src.glob("county*flow????.csv")):
        outflow = "outflow" in path.name
        encoding = "latin-1" if "1011" in path.name else "utf-8-sig"
        with open(path, encoding=encoding, newline="") as fh:
            reader = csv.reader(fh)
            header = [h.strip() for h in next(reader)]
            # The 2010-11 files use an older column layout.
            names = ("State_Code_Origin", "y1_statefips") if outflow else ("State_Code_Dest", "y2_statefips")
            col = next(header.index(n) for n in names if n in header)
            rows = [r for r in reader if r and r[col].strip().isdigit() and int(r[col]) == ILLINOIS]
        with open(RAW / "irs_migration" / path.name, "w", encoding=encoding.replace("-sig", ""), newline="") as fh:
            csv.writer(fh, lineterminator="\n").writerows([header, *rows])
        print(f"{path.name}: {len(rows):,} Illinois rows")


def extract_h2a(src: Path) -> None:
    with open(src, encoding="utf-8", newline="") as fh:
        rows = [[r[c] for c in H2A_COLUMNS] for r in csv.DictReader(fh)]
    with open(RAW / "h2a" / "h2a_illinois.csv", "w", encoding="utf-8", newline="") as fh:
        csv.writer(fh, lineterminator="\n").writerows([H2A_COLUMNS, *rows])
    print(f"h2a_illinois.csv: {len(rows):,} rows")


def extract_boundaries(src: Path) -> None:
    import geopandas as gpd
    shp = gpd.read_file(src)[["GEOID", "STATEFP", "NAME", "geometry"]]
    shp[shp.STATEFP == "17"].to_file(RAW / "boundaries" / "il_counties_2020.geojson", driver="GeoJSON")
    il = shp[shp.STATEFP == "17"][["GEOID", "geometry"]]
    pairs = gpd.sjoin(il, il, predicate="intersects", lsuffix="a", rsuffix="b")
    pairs = pairs[pairs.GEOID_a != pairs.GEOID_b].rename(columns={"GEOID_a": "fips_a", "GEOID_b": "fips_b"})
    pairs[["fips_a", "fips_b"]].sort_values(["fips_a", "fips_b"]).to_csv(
        RAW / "boundaries" / "il_county_neighbor_pairs.csv", index=False)
    print(f"il_counties_2020.geojson written; {len(pairs)} neighbor pairs")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    downloads = Path(sys.argv[1]).expanduser()
    for sub in ("irs_migration", "h2a", "boundaries"):
        (RAW / sub).mkdir(parents=True, exist_ok=True)
    extract_irs(downloads / "irs_migration")
    extract_h2a(downloads / "h2a" / "h2a_illinois.csv")
    extract_boundaries(downloads / "cb_2020_us_county_500k" / "cb_2020_us_county_500k.shp")
