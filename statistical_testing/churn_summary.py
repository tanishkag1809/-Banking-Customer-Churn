"""Reproduce the SQL segment counts and the three notebook tests from the CSV snapshot."""
import csv
import sqlite3
from collections import defaultdict
from contextlib import closing
from pathlib import Path

from scipy import stats

ROOT = Path(__file__).resolve().parents[1]


def load_snapshot(db):
    # Match the original SQL table names so the same reporting query runs in both engines.
    db.execute("ATTACH DATABASE ':memory:' AS dbo")
    db.execute("CREATE TABLE dbo.location (LocationId INTEGER PRIMARY KEY, Geography TEXT NOT NULL)")
    db.execute("""CREATE TABLE dbo.demographic (
        CustomerId INTEGER PRIMARY KEY, Gender TEXT, Age INTEGER, Salary REAL,
        LocationId INTEGER NOT NULL, Churned INTEGER NOT NULL CHECK (Churned IN (0, 1)))""")
    db.execute("""CREATE TABLE dbo.account (
        CustomerId INTEGER PRIMARY KEY, Tenure INTEGER, Balance REAL, NumProducts INTEGER,
        HasCreditCard INTEGER, IsActive INTEGER NOT NULL CHECK (IsActive IN (0, 1)))""")
    for table in ("location", "demographic", "account"):
        path = ROOT / "data" / "processed" / f"{table}.csv"
        with path.open(encoding="utf-8-sig", newline="") as handle:
            reader = csv.reader(handle)
            header = next(reader)
            columns = [row[1] for row in db.execute(f"PRAGMA dbo.table_info({table})")]
            if header != columns:
                raise ValueError(f"Unexpected schema in {path.name}")
            db.executemany(f"INSERT INTO dbo.{table} VALUES ({', '.join('?' for _ in columns)})", reader)

    query = """SELECT d.Churned, a.IsActive, ROUND(a.Balance, 2) AS Balance, l.Geography, a.Tenure
               FROM dbo.demographic AS d
               JOIN dbo.account AS a ON a.CustomerId = d.CustomerId
               JOIN dbo.location AS l ON l.LocationId = d.LocationId"""
    rows = list(db.execute(query))
    for table in ("demographic", "account"):
        count = db.execute(f"SELECT COUNT(*) FROM dbo.{table}").fetchone()[0]
        if len(rows) != count or not rows:
            raise ValueError(f"The join does not preserve the customer grain in {table}")
    return rows


def summarize():
    with closing(sqlite3.connect(":memory:")) as db:
        rows = load_snapshot(db)
        sql = (ROOT / "eda_queries" / "customer_churn_summary.sql").read_text(encoding="utf-8")
        segments = list(db.execute(sql))

    activity_counts = [[0, 0], [0, 0]]  # rows: retained/churned; columns: inactive/active
    balances = [[], []]
    tenure_by_country = defaultdict(list)
    for churned, active, balance, country, tenure in rows:
        activity_counts[churned][active] += 1
        balances[churned].append(balance)
        tenure_by_country[country].append(tenure)

    welch = stats.ttest_ind(balances[1], balances[0], equal_var=False)
    chi = stats.chi2_contingency(activity_counts, correction=True)
    anova = stats.f_oneway(*tenure_by_country.values())
    return segments, welch, chi, anova


if __name__ == "__main__":
    segments, welch, chi, anova = summarize()
    print(f"{'Segment':<20} {'Customers':>9} {'Churned':>8} {'Churn':>8}")
    for name, customers, churned, pct in segments:
        print(f"{name:<20} {customers:>9,} {churned:>8,} {pct:>7.2f}%")
    print(f"\nBalance by churn status (Welch): t={welch.statistic:.5f}, p={welch.pvalue:.6g}")
    print(f"Activity and churn (chi-square): chi2={chi.statistic:.5f}, df={chi.dof}, p={chi.pvalue:.6g}")
    print(f"Tenure across countries (ANOVA): F={anova.statistic:.5f}, p={anova.pvalue:.6g}")
