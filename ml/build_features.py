
from __future__ import annotations

import sys
import time
from pathlib import Path

import pandas as pd

ML_DIR = Path(__file__).resolve().parent
PROJECT_DIR = ML_DIR.parent

sys.path.insert(0, str(ML_DIR))

from data_loader import load_forecasting_data
from feature_engineering import build_historical_features


def main() -> None:
    start_time = time.perf_counter()

    output_dir = ML_DIR / "data" / "processed"
    output_dir.mkdir(parents=True, exist_ok=True)

    output_path = output_dir / "historical_features.parquet"

    print("=" * 65)
    print("RETAILIQ - HISTORICAL FEATURE GENERATION")
    print("=" * 65)

    print("\n1. Loading source data...")

    data = load_forecasting_data()

    train = data["train"]
    stores = data["stores"]
    holidays = data["holidays"]

    print(f"Training records: {len(train):,}")
    print(f"Stores: {len(stores):,}")
    print(f"Holiday records: {len(holidays):,}")

    print("\n2. Generating historical features...")

    features = build_historical_features(
        train,
        stores,
        holidays,
    )

    print(f"Generated rows: {len(features):,}")
    print(f"Generated columns: {len(features.columns):,}")

    print("\n3. Validating generated features...")

    expected_rows = 1688 * 54 * 33

    if len(features) != expected_rows:
        raise ValueError(
            f"Expected {expected_rows:,} rows, "
            f"received {len(features):,}."
        )

    if features.duplicated(
        ["date", "store_nbr", "family"]
    ).any():
        raise ValueError("Duplicate forecasting records detected.")

    required_columns = [
        "sales",
        "sales_lag_1",
        "sales_lag_7",
        "sales_rolling_mean_7",
        "is_onpromotion",
        "promotion_days_previous_7",
        "city",
        "is_holiday",
        "is_event",
        "is_work_day",
    ]

    missing_columns = set(required_columns) - set(features.columns)

    if missing_columns:
        raise ValueError(
            f"Missing required features: {sorted(missing_columns)}"
        )

    christmas = features[
        features["date"].dt.strftime("%m-%d").eq("12-25")
    ]

    missing_christmas = int(christmas["sales"].isna().sum())

    if missing_christmas != 4 * 54 * 33:
        raise ValueError(
            "Christmas missing-observation validation failed."
        )

    print("Duplicate records: 0")
    print("Required features: verified")
    print(
        f"Missing Christmas observations: "
        f"{missing_christmas:,}"
    )

    print("\n4. Saving compressed Parquet dataset...")

    features.to_parquet(
        output_path,
        engine="pyarrow",
        compression="zstd",
        index=False,
    )

    output_size_mb = output_path.stat().st_size / (1024 ** 2)

    elapsed = time.perf_counter() - start_time

    print("\n" + "=" * 65)
    print("FEATURE GENERATION COMPLETED")
    print("=" * 65)
    print(f"Output: {output_path}")
    print(f"Rows: {len(features):,}")
    print(f"Columns: {len(features.columns):,}")
    print(f"File size: {output_size_mb:.2f} MB")
    print(f"Execution time: {elapsed:.2f} seconds")


if __name__ == "__main__":
    main()
