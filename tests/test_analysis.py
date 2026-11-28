import sqlite3
import unittest
from contextlib import closing

from statistical_testing.churn_summary import ROOT, load_snapshot, summarize


class SnapshotAnalysisTests(unittest.TestCase):
    def test_cohort_counts_and_statistical_results(self):
        segments, welch, chi, anova = summarize()
        observed = {name: (size, exits) for name, size, exits, pct in segments}
        self.assertEqual(observed, {
            "All customers": (10000, 2037),
            "Inactive": (4849, 1302), "Active": (5151, 735),
            "Age under 30": (1641, 124), "Age over 50": (1261, 563),
            "Age 50 and older": (1395, 634),
        })
        for _, size, exits, pct in segments:
            self.assertAlmostEqual(pct, round(100 * exits / size, 2))
        self.assertAlmostEqual(chi.statistic, 242.98534164, places=6)
        self.assertEqual(chi.dof, 1)
        self.assertLess(chi.pvalue, .001)
        self.assertAlmostEqual(welch.pvalue, .17601046, places=6)
        self.assertAlmostEqual(anova.pvalue, .46986634, places=6)

    def test_sql_denominators(self):
        folder = ROOT / "eda_queries"
        with closing(sqlite3.connect(":memory:")) as db:
            load_snapshot(db)
            gender_sql = (folder / "ChurnRate Accross Genders.sql").read_text(encoding="utf-8")
            rates = {name: pct for name, _, _, pct in db.execute(gender_sql)}
            self.assertEqual(rates, {"Female": 25.07, "Male": 16.46})
            segment_sql = (folder / "Difference Average ChrunRate.sql").read_text(encoding="utf-8")
            segments = list(db.execute(segment_sql))
            country_rates = dict(db.execute("""
                SELECT l.Geography, AVG(CAST(d.Churned AS FLOAT))
                FROM dbo.demographic d JOIN dbo.location l ON d.LocationId = l.LocationId
                GROUP BY l.Geography
            """))
        self.assertEqual(len(segments), 18)
        for country, _, _, segment_rate, benchmark, difference in segments:
            self.assertAlmostEqual(benchmark, country_rates[country])
            self.assertAlmostEqual(difference, benchmark - segment_rate)
