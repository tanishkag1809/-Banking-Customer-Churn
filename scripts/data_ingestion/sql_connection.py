"""Load the three snapshot CSVs into the SQL Server schema, in one transaction."""
import csv
import os
from contextlib import closing
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

import pyodbc

DATA = Path(__file__).resolve().parents[2] / "data" / "processed"
DEFAULT_CONNECTION = (
    "Driver={ODBC Driver 18 for SQL Server};Server=.\\SQLEXPRESS;"
    "Database=BankChurn;Trusted_Connection=yes;TrustServerCertificate=yes;"
)


def money(value):
    return Decimal(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def flag(value):
    if value not in {"0", "1"}:
        raise ValueError(f"Expected binary flag, received {value!r}")
    return int(value)


# Names and converters follow the checked-in CSV headers and SQL types.
TABLES = {
    "location": {"LocationId": int, "Geography": str},
    "demographic": {
        "CustomerId": int, "Gender": str, "Age": int, "Salary": money,
        "LocationId": int, "Churned": flag,
    },
    "account": {
        "CustomerId": int, "Tenure": int, "Balance": money, "NumProducts": int,
        "HasCreditCard": flag, "IsActive": flag,
    },
}


def read_rows(table, fields):
    with (DATA / f"{table}.csv").open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != list(fields):
            raise ValueError(f"Unexpected columns in {table}.csv")
        rows = [tuple(convert(row[name]) for name, convert in fields.items()) for row in reader]
    if not rows or len({row[0] for row in rows}) != len(rows):
        raise ValueError(f"Empty table or duplicate primary keys in {table}.csv")
    return sorted(rows, key=lambda row: row[0])


def load_snapshot(connection):
    with closing(connection.cursor()) as cursor:
        cursor.execute("SET XACT_ABORT ON")
        for table, fields in TABLES.items():
            rows = read_rows(table, fields)
            columns = ", ".join(f"[{name}]" for name in fields)
            key = next(iter(fields))
            cursor.execute(
                f"SELECT {columns} FROM dbo.[{table}] WITH (TABLOCKX, HOLDLOCK) ORDER BY [{key}]"
            )
            existing = [tuple(row) for row in cursor.fetchall()]
            if existing:
                if existing != rows:
                    raise ValueError(f"dbo.{table} differs from the supplied snapshot; load cancelled.")
                continue
            placeholders = ", ".join("?" for _ in fields)
            cursor.executemany(
                f"INSERT INTO dbo.[{table}] ({columns}) VALUES ({placeholders})", rows
            )


if __name__ == "__main__":
    settings = os.environ.get("BANK_CHURN_CONNECTION", DEFAULT_CONNECTION)
    with closing(pyodbc.connect(settings, autocommit=False, timeout=10)) as connection:
        with connection:
            load_snapshot(connection)
    print("Location, demographic and account tables match the supplied snapshot.")
