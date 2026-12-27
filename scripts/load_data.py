"""Load the F1 World Championship CSVs into a SQLite database.

1. Download the dataset from Kaggle: "Formula 1 World Championship (1950 - 2024)"
   (search Kaggle for it; it's the Ergast-style set with races.csv, results.csv, drivers.csv, ...).
2. Unzip the CSVs into data/raw/
3. Run:  python scripts/load_data.py
"""

import sqlite3
from pathlib import Path

import pandas as pd

RAW = Path("data/raw")
DB = Path("data/f1.db")


def main():
    csvs = sorted(RAW.glob("*.csv"))
    if not csvs:
        raise SystemExit(f"No CSVs found in {RAW}/ - download and unzip the dataset first.")
    DB.unlink(missing_ok=True)
    with sqlite3.connect(DB) as conn:
        for path in csvs:
            # The dataset uses "\N" for missing values.
            df = pd.read_csv(path, na_values=["\\N"])
            df.to_sql(path.stem, conn, index=False)
            print(f"{path.stem:<25} {len(df):>8,} rows")
    print(f"\nWrote {DB}")


if __name__ == "__main__":
    main()
