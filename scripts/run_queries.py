"""Run every query in sql/queries, print the answers and save them to results/.

    python scripts/run_queries.py
"""
import csv
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    path = ROOT / "farm_migration.db"
    if not path.exists():
        raise SystemExit("Build the database first: python scripts/build_db.py")
    db = sqlite3.connect(path)
    (ROOT / "results").mkdir(exist_ok=True)
    for file in sorted((ROOT / "sql" / "queries").glob("*.sql")):
        sql = file.read_text()
        cur = db.execute(sql)
        header, rows = [c[0] for c in cur.description], cur.fetchall()
        with open(ROOT / "results" / f"{file.stem}.csv", "w", newline="") as fh:
            csv.writer(fh, lineterminator="\n").writerows([header, *rows])
        cells = [["" if v is None else str(v) for v in r] for r in [header, *rows]]
        width = [max(map(len, col)) for col in zip(*cells)]
        print(f"\n{file.stem}  {sql.splitlines()[0]}")
        for r in cells:
            print("  " + "  ".join(v.ljust(n) for v, n in zip(r, width)).rstrip())
    db.close()


if __name__ == "__main__":
    main()
