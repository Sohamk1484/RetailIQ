
import sqlite3
import time
from pathlib import Path

import pandas as pd


# --------------------------------------------------
# Paths and configuration
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]

SOURCE_FILE = (
    PROJECT_ROOT
    / "ml"
    / "data"
    / "processed"
    / "historical_features.parquet"
)

DATABASE_FILE = (
    PROJECT_ROOT
    / "backend"
    / "data"
    / "retailiq_analytics.db"
)

SOURCE_COLUMNS = [
    "date",
    "store_nbr",
    "family",
    "sales",
    "onpromotion",
    "city",
    "state",
    "type",
    "cluster",
]


# --------------------------------------------------
# Helpers
# --------------------------------------------------

def write_table(
    connection,
    dataframe,
    table_name,
):
    dataframe.to_sql(
        table_name,
        connection,
        if_exists="replace",
        index=False,
        chunksize=10000,
    )

    print(
        f"Created {table_name}: "
        f"{len(dataframe):,} rows"
    )


# --------------------------------------------------
# Main database construction
# --------------------------------------------------

def main():
    start_time = time.time()

    if not SOURCE_FILE.exists():
        raise FileNotFoundError(
            f"Historical dataset not found: {SOURCE_FILE}"
        )

    print("Loading historical forecasting features...")

    df = pd.read_parquet(
        SOURCE_FILE,
        columns=SOURCE_COLUMNS,
    )

    print(f"Loaded rows: {len(df):,}")

    # Exclude missing Christmas observations.
    df = df.dropna(subset=["sales"]).copy()

    df["date"] = pd.to_datetime(df["date"]).dt.strftime(
        "%Y-%m-%d"
    )

    df["sales"] = df["sales"].astype("float64")
    df["onpromotion"] = (
        df["onpromotion"].fillna(0).astype("int64")
    )

    df["year"] = df["date"].str[:4].astype("int16")
    df["month"] = df["date"].str[5:7].astype("int8")

    print(f"Valid sales observations: {len(df):,}")

    # --------------------------------------------------
    # 1. Overall daily sales
    # --------------------------------------------------

    daily_sales = (
        df.groupby("date", as_index=False)
        .agg(
            total_sales=("sales", "sum"),
            promotion_items=("onpromotion", "sum"),
        )
        .sort_values("date")
    )

    # --------------------------------------------------
    # 2. Store-level daily sales
    # --------------------------------------------------

    store_daily_sales = (
        df.groupby(
            ["date", "store_nbr"],
            as_index=False,
        )
        .agg(
            total_sales=("sales", "sum"),
            promotion_items=("onpromotion", "sum"),
        )
        .sort_values(["date", "store_nbr"])
    )

    # --------------------------------------------------
    # 3. Product-family daily sales
    # --------------------------------------------------

    family_daily_sales = (
        df.groupby(
            ["date", "family"],
            as_index=False,
        )
        .agg(
            total_sales=("sales", "sum"),
            promotion_items=("onpromotion", "sum"),
        )
        .sort_values(["date", "family"])
    )

    # --------------------------------------------------
    # 4. Monthly store and family performance
    # --------------------------------------------------

    monthly_store_family_sales = (
        df.groupby(
            [
                "year",
                "month",
                "store_nbr",
                "family",
            ],
            as_index=False,
        )
        .agg(
            total_sales=("sales", "sum"),
            promotion_items=("onpromotion", "sum"),
        )
        .sort_values(
            ["year", "month", "store_nbr", "family"]
        )
    )

    # --------------------------------------------------
    # 5. Store dimension
    # --------------------------------------------------

    stores = (
        df[
            [
                "store_nbr",
                "city",
                "state",
                "type",
                "cluster",
            ]
        ]
        .drop_duplicates(subset=["store_nbr"])
        .sort_values("store_nbr")
    )

    if stores["store_nbr"].nunique() != 54:
        raise ValueError(
            "Expected 54 unique stores."
        )

    # --------------------------------------------------
    # Create SQLite database
    # --------------------------------------------------

    DATABASE_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    if DATABASE_FILE.exists():
        DATABASE_FILE.unlink()

    print("\nBuilding SQLite analytics database...")

    with sqlite3.connect(DATABASE_FILE) as connection:

        connection.execute("PRAGMA journal_mode=OFF")
        connection.execute("PRAGMA synchronous=OFF")
        connection.execute("PRAGMA temp_store=MEMORY")

        write_table(
            connection,
            daily_sales,
            "daily_sales",
        )

        write_table(
            connection,
            store_daily_sales,
            "store_daily_sales",
        )

        write_table(
            connection,
            family_daily_sales,
            "family_daily_sales",
        )

        write_table(
            connection,
            monthly_store_family_sales,
            "monthly_store_family_sales",
        )

        write_table(
            connection,
            stores,
            "stores",
        )

        # Indexes for common analytical queries.
        connection.executescript(
            """
            CREATE INDEX idx_daily_date
            ON daily_sales(date);

            CREATE INDEX idx_store_daily_date
            ON store_daily_sales(date);

            CREATE INDEX idx_store_daily_store
            ON store_daily_sales(store_nbr);

            CREATE INDEX idx_family_daily_date
            ON family_daily_sales(date);

            CREATE INDEX idx_family_daily_family
            ON family_daily_sales(family);

            CREATE INDEX idx_monthly_period
            ON monthly_store_family_sales(year, month);

            CREATE INDEX idx_monthly_store
            ON monthly_store_family_sales(store_nbr);

            CREATE INDEX idx_monthly_family
            ON monthly_store_family_sales(family);
            """
        )

        connection.commit()

        # Verify table counts.
        print("\nDatabase verification:")

        tables = [
            "daily_sales",
            "store_daily_sales",
            "family_daily_sales",
            "monthly_store_family_sales",
            "stores",
        ]

        for table in tables:
            count = connection.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]

            print(f"{table}: {count:,} rows")

    elapsed = time.time() - start_time
    database_size = DATABASE_FILE.stat().st_size / (
        1024 * 1024
    )

    print("\n" + "=" * 55)
    print("RETAILIQ SQL DATABASE CREATED SUCCESSFULLY")
    print("=" * 55)
    print(f"Database: {DATABASE_FILE}")
    print(f"Database size: {database_size:.2f} MB")
    print(f"Execution time: {elapsed:.2f} seconds")


if __name__ == "__main__":
    main()
