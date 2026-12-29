"""Rebuild the database in a temporary file and check it against the source files and the written report.

    python -m unittest discover tests        (or: pytest)
"""
import csv
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_db  # noqa: E402


class ReportNumbers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.path = Path(cls.tmp.name) / "a.db"
        cls.db, cls.unmatched = build_db.build(cls.path)
        cls.db.row_factory = sqlite3.Row

    @classmethod
    def tearDownClass(cls):
        cls.db.close()
        cls.tmp.cleanup()

    def query(self, name):
        return self.db.execute((ROOT / "sql" / "queries" / name).read_text()).fetchall()

    # --- loading ---

    def test_rebuild_is_identical(self):
        other, _ = build_db.build(Path(self.tmp.name) / "b.db")
        self.assertEqual(list(self.db.iterdump()), list(other.iterdump()))
        other.close()

    def test_every_county_has_every_irs_year(self):
        n, years, low = self.db.execute(
            "SELECT COUNT(*), COUNT(DISTINCT year), MIN(out_returns) FROM migration_total").fetchone()
        self.assertEqual((n, years), (102 * 11, 11))
        self.assertGreater(low, 0)

    def test_flows_add_up_to_irs_totals(self):
        """Named plus 'other' moves must equal the IRS's own county total. This catches double counting.

        Known IRS error: for 21 very small county-years the published total covers same-state
        moves only, so it is short by exactly the out-of-state bucket.
        """
        rows = self.db.execute("""
            SELECT t.fips, t.year, SUM(f.returns) - t.out_returns AS extra,
                   SUM(f.returns) FILTER (WHERE f.bucket = 'other_diff_state') AS out_of_state
            FROM migration_total t JOIN migration_flow f ON f.origin_fips = t.fips AND f.year = t.year
            GROUP BY t.fips, t.year""").fetchall()
        self.assertEqual(len(rows), 102 * 11)
        off = [r for r in rows if r["extra"] != 0]
        self.assertEqual(len(off), 21)
        for r in off:
            self.assertEqual(r["extra"], r["out_of_state"], tuple(r))

    def test_withheld_values_are_null_not_zero(self):
        with open(ROOT / "data/raw/usda/2007-2022_IL_hiredagworkers.csv", encoding="utf-8-sig") as fh:
            published = sum(int(r["Value"].replace(",", "")) for r in csv.DictReader(fh)
                            if r["Domain"] == "TOTAL" and r["Geo Level"] == "COUNTY" and "(" not in r["Value"])
        self.assertEqual(self.db.execute("SELECT SUM(hired_workers) FROM ag_census").fetchone()[0], published)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM ag_census WHERE hired_workers = 0").fetchone()[0], 0)

    def test_neighbors_are_symmetric(self):
        self.assertEqual(self.db.execute("""SELECT COUNT(*) FROM county_neighbor a WHERE NOT EXISTS
            (SELECT 1 FROM county_neighbor b WHERE b.fips_a = a.fips_b AND b.fips_b = a.fips_a)""").fetchone()[0], 0)

    def test_h2a_misspellings_are_matched(self):
        named = [u for u in self.unmatched if u[1].strip()]
        self.assertEqual(sorted(u[1] for u in named), ["IL", "USA", "United States", "illinois"])

    # --- numbers in the written report ---

    def test_statewide_farm_jobs(self):
        workers = {r["year"]: r["hired_workers"] for r in self.query("01_farm_jobs_by_year.sql")}
        self.assertEqual((workers[2012], workers[2017], workers[2022]), (63832, 55584, 52989))

    def test_top_losses(self):
        rows = self.query("02_largest_job_losses.sql")
        self.assertEqual([(r["county"], r["change"]) for r in rows[:6]],
                         [("Henry County", -718), ("Madison County", -558), ("Kankakee County", -551),
                          ("DeKalb County", -547), ("Will County", -460), ("Bureau County", -454)])
        self.assertEqual(sum(r["county_type"] == "metro" for r in rows), 8)

    def test_job_loss_vs_migration(self):
        top, other = self.query("03_job_loss_vs_migration.sql")
        self.assertEqual(tuple(top)[1:], (15, 15, -8.7))
        self.assertEqual(tuple(other)[1:], (85, 76, -9.4))

    def test_destination_shares(self):
        shares = [tuple(r)[3:] for r in self.query("04_where_movers_went.sql")]
        self.assertEqual(shares, [(64.9, 4.4, 1.3, 28.8, 0.6), (65.8, 2.1, 1.4, 30.1, 0.6),
                                  (46.2, 50.3, 0.7, 2.4, 0.5), (49.0, 6.1, 1.2, 42.4, 1.3),
                                  (55.4, 20.0, 2.4, 20.0, 2.3)])

    def test_h2a(self):
        rows = [tuple(r)[1:3] for r in self.query("07_h2a_growth.sql")]
        self.assertEqual(rows, [(1904, 4393), (309, 1543), (504, 1524)])

    def test_correlations(self):
        r = {row["comparison"]: row["pearson_r"] for row in self.query("08_correlations.sql")}
        self.assertEqual(sorted(r.values()), [-0.08, -0.02, 0.31])

    def test_saved_results_are_current(self):
        for file in sorted((ROOT / "sql" / "queries").glob("*.sql")):
            with open(ROOT / "results" / f"{file.stem}.csv", newline="") as fh:
                saved = list(csv.reader(fh))[1:]
            fresh = [["" if v is None else str(v) for v in r] for r in self.query(file.name)]
            self.assertEqual(saved, fresh, file.name)


if __name__ == "__main__":
    unittest.main()
