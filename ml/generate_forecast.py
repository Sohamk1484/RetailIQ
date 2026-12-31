
from pathlib import Path
import sys
import time

import joblib
import numpy as np
import pandas as pd

# Allow imports from the ml directory.
ML_DIR = Path(__file__).resolve().parent
PROJECT_DIR = ML_DIR.parent

if str(ML_DIR) not in sys.path:
    sys.path.insert(0, str(ML_DIR))

from data_loader import (
    load_test_data,
    load_store_data,
    load_holiday_data,
)

from feature_engineering import (
    add_calendar_features,
    add_store_features,
    add_holiday_features,
)

from train_model import (
    FEATURE_COLUMNS,
    CATEGORICAL_FEATURES,
    DYNAMIC_FEATURES,
    load_feature_data,
    initialize_series_history,
    create_dynamic_features,
)

MODEL_PATH = ML_DIR / "artifacts" / "retailiq_lightgbm_model.joblib"
OUTPUT_DIR = ML_DIR / "outputs"
OUTPUT_PATH = (
    OUTPUT_DIR / "forecast_2017-08-16_to_2017-08-31.csv"
)

EXPECTED_DAYS = 16
EXPECTED_SERIES = 54 * 33
EXPECTED_ROWS = EXPECTED_DAYS * EXPECTED_SERIES


def generate_forecast():

    start_time = time.time()

    print("=" * 65)
    print("RETAILIQ - PRODUCTION SALES FORECAST")
    print("=" * 65)

    # ---------------------------------------------------------
    # 1. Load the trained model.
    # ---------------------------------------------------------

    print("\nLoading production model...")

    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            f"Production model not found: {MODEL_PATH}"
        )

    model = joblib.load(MODEL_PATH)

    print("Model loaded successfully.")

    # ---------------------------------------------------------
    # 2. Load historical features and initialize series history.
    # ---------------------------------------------------------

    print("\nLoading historical forecasting features...")

    historical = load_feature_data()

    if historical["date"].max() != pd.Timestamp("2017-08-15"):
        raise ValueError(
            "Unexpected historical cutoff date."
        )

    if historical["sales"].notna().sum() != 3_000_888:
        raise ValueError(
            "Unexpected number of observed historical sales."
        )

    category_levels = {
        column: historical[column].cat.categories
        for column in CATEGORICAL_FEATURES
    }

    states = initialize_series_history(historical)

    if len(states) != EXPECTED_SERIES:
        raise ValueError(
            f"Expected {EXPECTED_SERIES} series, "
            f"found {len(states)}."
        )

    print(f"Historical series initialized: {len(states):,}")

    # ---------------------------------------------------------
    # 3. Load future dates and known promotion information.
    # ---------------------------------------------------------

    print("\nLoading future prediction inputs...")

    future = load_test_data(
        category_levels["family"]
    )

    stores = load_store_data()
    holidays = load_holiday_data()

    if len(future) != EXPECTED_ROWS:
        raise ValueError(
            f"Expected {EXPECTED_ROWS:,} future records, "
            f"found {len(future):,}."
        )

    if future["date"].min() != pd.Timestamp("2017-08-16"):
        raise ValueError("Unexpected forecast start date.")

    if future["date"].max() != pd.Timestamp("2017-08-31"):
        raise ValueError("Unexpected forecast end date.")

    # Build static and known future features.
    future = add_calendar_features(future)

    future = add_store_features(
        future,
        stores,
    )

    future["is_onpromotion"] = (
        future["onpromotion"].gt(0).astype("float32")
    )

    future = add_holiday_features(
        future,
        stores,
        holidays,
    )

    future = future.sort_values(
        ["date", "store_nbr", "family"]
    ).reset_index(drop=True)

    # ---------------------------------------------------------
    # 4. Validate model input categories.
    # ---------------------------------------------------------

    for column in CATEGORICAL_FEATURES:

        future[column] = pd.Categorical(
            future[column],
            categories=category_levels[column],
        )

        if future[column].isna().any():
            raise ValueError(
                f"Unknown category detected in {column}."
            )

    print(f"Future records: {len(future):,}")
    print(
        f"Forecast dates: {future['date'].min().date()} "
        f"to {future['date'].max().date()}"
    )

    # ---------------------------------------------------------
    # 5. Recursive production forecasting.
    # ---------------------------------------------------------

    print("\nGenerating recursive forecasts...")

    results = []

    forecast_dates = sorted(future["date"].unique())

    base_features = [
        column
        for column in FEATURE_COLUMNS
        if column not in DYNAMIC_FEATURES
    ]

    for day_number, forecast_date in enumerate(
        forecast_dates,
        start=1,
    ):

        day = future.loc[
            future["date"] == forecast_date
        ].copy()

        feature_rows = []
        day_keys = []

        # Build each store-family prediction using its own
        # historical observations and previous predictions.
        for _, row in day.iterrows():

            key = (
                int(row["store_nbr"]),
                str(row["family"]),
            )

            if key not in states:
                raise ValueError(
                    f"Missing historical series: {key}"
                )

            state = states[key]

            dynamic = create_dynamic_features(
                state["sales"],
                state["promotion"],
                state["items"],
            )

            feature_row = {
                column: row[column]
                for column in base_features
            }

            feature_row.update(dynamic)

            feature_rows.append(feature_row)
            day_keys.append(key)

        X_future = pd.DataFrame(
            feature_rows,
            columns=FEATURE_COLUMNS,
        )

        # Preserve the exact training category definitions.
        for column in CATEGORICAL_FEATURES:

            X_future[column] = pd.Categorical(
                X_future[column],
                categories=category_levels[column],
            )

        if list(X_future.columns) != FEATURE_COLUMNS:
            raise ValueError(
                "Production feature order does not match training."
            )

        if len(X_future) != EXPECTED_SERIES:
            raise ValueError(
                f"Unexpected daily record count: {len(X_future)}"
            )

        # Predict this day.
        predictions = model.predict(X_future)

        predictions = np.maximum(
            np.asarray(predictions, dtype=np.float64),
            0,
        )

        if not np.isfinite(predictions).all():
            raise ValueError(
                f"Invalid predictions on {forecast_date}."
            )

        # Save predictions and update history.
        day_results = day[
            ["id", "date", "store_nbr", "family"]
        ].copy()

        day_results["predicted_sales"] = predictions

        results.append(day_results)

        for index, key in enumerate(day_keys):

            state = states[key]
            row = day.iloc[index]

            # Crucially, use our prediction rather than
            # unavailable actual future sales.
            state["sales"].append(
                float(predictions[index])
            )

            state["promotion"].append(
                float(row["is_onpromotion"])
            )

            state["items"].append(
                float(row["onpromotion"])
            )

        print(
            f"Day {day_number:02d}/{EXPECTED_DAYS}: "
            f"{pd.Timestamp(forecast_date).date()} "
            f"| {len(predictions):,} predictions"
        )

    # ---------------------------------------------------------
    # 6. Save and validate the forecast.
    # ---------------------------------------------------------

    forecast = pd.concat(
        results,
        ignore_index=True,
    )

    forecast = forecast.sort_values(
        "id"
    ).reset_index(drop=True)

    if len(forecast) != EXPECTED_ROWS:
        raise ValueError("Final forecast row count mismatch.")

    if forecast["id"].duplicated().any():
        raise ValueError("Duplicate forecast IDs detected.")

    if not np.isfinite(
        forecast["predicted_sales"].to_numpy()
    ).all():
        raise ValueError("Invalid values in final forecast.")

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    forecast.to_csv(
        OUTPUT_PATH,
        index=False,
    )

    # ---------------------------------------------------------
    # 7. Report.
    # ---------------------------------------------------------

    elapsed = time.time() - start_time

    print("\n" + "=" * 65)
    print("PRODUCTION FORECAST COMPLETED")
    print("=" * 65)

    print(f"Forecast records: {len(forecast):,}")
    print(f"Forecast days: {EXPECTED_DAYS}")
    print(f"Store-family series: {EXPECTED_SERIES:,}")

    print(
        f"Prediction minimum: "
        f"{forecast['predicted_sales'].min():.2f}"
    )

    print(
        f"Prediction maximum: "
        f"{forecast['predicted_sales'].max():.2f}"
    )

    print(
        f"Average prediction: "
        f"{forecast['predicted_sales'].mean():.2f}"
    )

    print(f"Execution time: {elapsed:.2f} seconds")
    print(f"\nSaved forecast: {OUTPUT_PATH}")

    print("\nSample predictions:")
    print(forecast.head(10).to_string(index=False))

    print("\nSUCCESS: Production forecasting pipeline verified.")


if __name__ == "__main__":
    generate_forecast()
