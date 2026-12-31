
from collections import deque
from pathlib import Path
import time
import warnings

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error


# ---------------------------------------------------------
# CONFIGURATION
# ---------------------------------------------------------

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = PROJECT_DIR / "ml/data/processed/historical_features.parquet"
REPORT_DIR = PROJECT_DIR / "ml/reports"

VALIDATION_ORIGINS = [
    "2017-06-12",
    "2017-06-28",
    "2017-07-14",
]

HORIZON = 16

CATEGORICAL_FEATURES = [
    "store_nbr",
    "family",
    "city",
    "state",
    "type",
]

DYNAMIC_FEATURES = [
    "sales_lag_1",
    "sales_lag_7",
    "sales_lag_14",
    "sales_lag_21",
    "sales_lag_28",
    "sales_rolling_mean_7",
    "sales_rolling_mean_14",
    "sales_rolling_mean_28",
    "sales_rolling_std_7",
    "sales_observation_count_7",
    "sales_rolling_std_28",
    "sales_observation_count_28",
    "promotion_item_count_lag_1",
    "promotion_days_previous_7",
    "promotion_days_previous_28",
    "promotion_indicator_lag_1",
]

FEATURE_COLUMNS = [
    "store_nbr",
    "family",
    "day_of_week",
    "day_of_month",
    "month",
    "quarter",
    "year",
    "day_of_year",
    "is_weekend",
    "sales_lag_1",
    "sales_lag_7",
    "sales_lag_14",
    "sales_lag_21",
    "sales_lag_28",
    "sales_rolling_mean_7",
    "sales_rolling_mean_14",
    "sales_rolling_mean_28",
    "sales_rolling_std_7",
    "sales_observation_count_7",
    "sales_rolling_std_28",
    "sales_observation_count_28",
    "city",
    "state",
    "type",
    "cluster",
    "onpromotion",
    "is_onpromotion",
    "promotion_item_count_lag_1",
    "promotion_days_previous_7",
    "promotion_days_previous_28",
    "promotion_indicator_lag_1",
    "is_holiday",
    "is_additional",
    "is_transfer",
    "is_bridge",
    "is_event",
    "is_work_day",
    "is_national",
    "is_regional",
    "is_local",
]


# ---------------------------------------------------------
# DATA AND FEATURE PREPARATION
# ---------------------------------------------------------

def load_feature_data():
    print("Loading historical feature dataset...")

    required_columns = [
        "date",
        "sales",
        *FEATURE_COLUMNS,
    ]

    df = pd.read_parquet(
        DATA_PATH,
        columns=required_columns,
    )

    df["date"] = pd.to_datetime(df["date"])

    for column in CATEGORICAL_FEATURES:
        df[column] = df[column].astype("category")

    print(f"Loaded rows: {len(df):,}")
    print(f"Model features: {len(FEATURE_COLUMNS)}")
    print(
        f"Date range: {df['date'].min().date()} "
        f"to {df['date'].max().date()}"
    )

    return df


def calculate_rolling_statistics(values, window):
    recent = np.asarray(
        list(values)[-window:],
        dtype=np.float64,
    )

    valid = recent[np.isfinite(recent)]

    count = len(valid)

    if count == 0:
        mean = np.nan
    else:
        mean = float(np.mean(valid))

    if count < 2:
        std = np.nan
    else:
        std = float(np.std(valid, ddof=1))

    return mean, std, count


def calculate_promotion_sum(values, window):
    recent = np.asarray(
        list(values)[-window:],
        dtype=np.float64,
    )

    valid = recent[np.isfinite(recent)]

    if len(valid) == 0:
        return np.nan

    return float(np.sum(valid))


def create_dynamic_features(sales_history, promotion_history, item_history):
    sales = list(sales_history)
    promotion = list(promotion_history)
    items = list(item_history)

    features = {}

    for lag in [1, 7, 14, 21, 28]:
        features[f"sales_lag_{lag}"] = (
            sales[-lag] if len(sales) >= lag else np.nan
        )

    for window in [7, 14, 28]:
        mean, std, count = calculate_rolling_statistics(
            sales,
            window,
        )

        features[f"sales_rolling_mean_{window}"] = mean

        if window in [7, 28]:
            features[f"sales_rolling_std_{window}"] = std
            features[f"sales_observation_count_{window}"] = count

    features["promotion_item_count_lag_1"] = (
        items[-1] if items else np.nan
    )

    features["promotion_days_previous_7"] = calculate_promotion_sum(
        promotion,
        7,
    )

    features["promotion_days_previous_28"] = calculate_promotion_sum(
        promotion,
        28,
    )

    features["promotion_indicator_lag_1"] = (
        promotion[-1] if promotion else np.nan
    )

    return features


# ---------------------------------------------------------
# INITIALIZE RECURSIVE SERIES HISTORY
# ---------------------------------------------------------

def initialize_series_history(history):
    states = {}

    grouped = history.groupby(
        ["store_nbr", "family"],
        observed=True,
        sort=False,
    )

    for key, group in grouped:
        series_key = (
            int(key[0]),
            str(key[1]),
        )

        states[series_key] = {
            "sales": deque(
                group["sales"].to_numpy(dtype=np.float64),
                maxlen=28,
            ),
            "promotion": deque(
                group["is_onpromotion"].to_numpy(dtype=np.float64),
                maxlen=28,
            ),
            "items": deque(
                group["onpromotion"].to_numpy(dtype=np.float64),
                maxlen=28,
            ),
        }

    return states


# ---------------------------------------------------------
# RECURSIVE FORECASTING
# ---------------------------------------------------------

def recursive_forecast(model, df, origin, category_levels):
    forecast_start = origin + pd.Timedelta(days=1)
    forecast_end = origin + pd.Timedelta(days=HORIZON)

    history = df.loc[df["date"] <= origin]

    future = df.loc[
        (df["date"] >= forecast_start)
        & (df["date"] <= forecast_end)
    ]

    expected_rows = 1782 * HORIZON

    if len(future) != expected_rows:
        raise ValueError(
            f"Unexpected forecast row count: {len(future):,}; "
            f"expected {expected_rows:,}."
        )

    states = initialize_series_history(history)

    predictions = []
    actuals = []

    forecast_dates = pd.date_range(
        forecast_start,
        forecast_end,
        freq="D",
    )

    for forecast_date in forecast_dates:
        day = future.loc[
            future["date"] == forecast_date
        ]

        feature_rows = []
        day_keys = []

        for _, row in day.iterrows():
            key = (
                int(row["store_nbr"]),
                str(row["family"]),
            )

            state = states[key]

            dynamic = create_dynamic_features(
                state["sales"],
                state["promotion"],
                state["items"],
            )

            feature_row = {
                column: row[column]
                for column in FEATURE_COLUMNS
                if column not in DYNAMIC_FEATURES
            }

            feature_row.update(dynamic)

            feature_rows.append(feature_row)
            day_keys.append(key)

        X_future = pd.DataFrame(
            feature_rows,
            columns=FEATURE_COLUMNS,
        )

        for column in CATEGORICAL_FEATURES:
            X_future[column] = pd.Categorical(
                X_future[column],
                categories=category_levels[column],
            )

        day_predictions = model.predict(X_future)

        # Sales cannot be negative.
        day_predictions = np.maximum(
            day_predictions,
            0,
        )

        # Store actual values only for evaluation.
        # They are never used to update forecast history.
        day_actuals = day["sales"].to_numpy(
            dtype=np.float64
        )

        predictions.extend(day_predictions)
        actuals.extend(day_actuals)

        # Update histories with predictions, not actual sales.
        for index, key in enumerate(day_keys):
            state = states[key]
            row = day.iloc[index]

            state["sales"].append(
                float(day_predictions[index])
            )

            state["promotion"].append(
                float(row["is_onpromotion"])
            )

            state["items"].append(
                float(row["onpromotion"])
            )

    return (
        np.asarray(predictions, dtype=np.float64),
        np.asarray(actuals, dtype=np.float64),
    )


# ---------------------------------------------------------
# METRICS
# ---------------------------------------------------------

def calculate_metrics(actual, predicted):
    mae = mean_absolute_error(
        actual,
        predicted,
    )

    rmse = np.sqrt(
        mean_squared_error(
            actual,
            predicted,
        )
    )

    denominator = np.sum(np.abs(actual))

    wape = (
        np.sum(np.abs(actual - predicted))
        / denominator
        * 100
        if denominator > 0
        else np.nan
    )

    return {
        "MAE": mae,
        "RMSE": rmse,
        "WAPE_percent": wape,
    }


# ---------------------------------------------------------
# MAIN TRAINING AND EVALUATION
# ---------------------------------------------------------

def main():
    start_time = time.time()

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    print("=" * 65)
    print("RETAILIQ - LIGHTGBM RECURSIVE FORECASTING")
    print("=" * 65)

    df = load_feature_data()

    category_levels = {
        column: df[column].cat.categories
        for column in CATEGORICAL_FEATURES
    }

    fold_results = []
    pooled_predictions = []
    pooled_actuals = []

    for fold_number, origin_string in enumerate(
        VALIDATION_ORIGINS,
        start=1,
    ):
        origin = pd.Timestamp(origin_string)

        print("\n" + "=" * 65)
        print(f"FOLD {fold_number}")
        print("=" * 65)

        training = df.loc[
            (df["date"] <= origin)
            & df["sales"].notna()
        ]

        X_train = training[FEATURE_COLUMNS].copy()

        y_train = training["sales"].to_numpy(
            dtype=np.float64
        )

        print(f"Training origin: {origin.date()}")
        print(f"Training rows: {len(X_train):,}")
        print(f"Training target mean: {y_train.mean():.3f}")

        model = lgb.LGBMRegressor(
            objective="regression_l1",
            n_estimators=300,
            learning_rate=0.05,
            num_leaves=31,
            max_bin=127,
            min_child_samples=100,
            subsample=0.8,
            subsample_freq=1,
            colsample_bytree=0.8,
            reg_lambda=1.0,
            random_state=42,
            n_jobs=-1,
            verbosity=-1,
        )

        print("\nTraining LightGBM...")

        model.fit(
            X_train,
            y_train,
            categorical_feature="auto",
        )

        print("Training completed.")

        del X_train
        del y_train
        del training

        print("\nRunning recursive 16-day forecast...")

        predicted, actual = recursive_forecast(
            model,
            df,
            origin,
            category_levels,
        )

        if len(predicted) != 1782 * HORIZON:
            raise ValueError(
                "Unexpected number of forecast predictions."
            )

        if not np.isfinite(actual).all():
            raise ValueError(
                "Validation actuals contain missing or infinite values."
            )

        if not np.isfinite(predicted).all():
            raise ValueError(
                "Model predictions contain missing or infinite values."
            )

        metrics = calculate_metrics(
            actual,
            predicted,
        )

        result = {
            "fold": fold_number,
            "origin": origin.date().isoformat(),
            "forecast_start": (
                origin + pd.Timedelta(days=1)
            ).date().isoformat(),
            "forecast_end": (
                origin + pd.Timedelta(days=HORIZON)
            ).date().isoformat(),
            "training_rows": len(df.loc[
                (df["date"] <= origin)
                & df["sales"].notna()
            ]),
            **metrics,
        }

        fold_results.append(result)

        pooled_predictions.append(predicted)
        pooled_actuals.append(actual)

        print("\nFOLD RESULTS")
        print(f"MAE:  {metrics['MAE']:.3f}")
        print(f"RMSE: {metrics['RMSE']:.3f}")
        print(f"WAPE: {metrics['WAPE_percent']:.2f}%")

        del model

    # -----------------------------------------------------
    # POOLED RESULTS
    # -----------------------------------------------------

    all_predictions = np.concatenate(
        pooled_predictions
    )

    all_actuals = np.concatenate(
        pooled_actuals
    )

    pooled_metrics = calculate_metrics(
        all_actuals,
        all_predictions,
    )

    print("\n" + "=" * 65)
    print("POOLED VALIDATION RESULTS")
    print("=" * 65)

    print(f"MAE:  {pooled_metrics['MAE']:.3f}")
    print(f"RMSE: {pooled_metrics['RMSE']:.3f}")
    print(f"WAPE: {pooled_metrics['WAPE_percent']:.2f}%")

    print("\nOFFICIAL BASELINE COMPARISON")
    print("Previous-week baseline MAE: 74.456")
    print("Previous-week baseline RMSE: 294.502")
    print("Previous-week baseline WAPE: 15.70%")

    fold_results.append({
        "fold": "pooled",
        "origin": "combined",
        "forecast_start": "2017-06-13",
        "forecast_end": "2017-07-30",
        "training_rows": np.nan,
        **pooled_metrics,
    })

    results_df = pd.DataFrame(fold_results)

    output_path = REPORT_DIR / "lightgbm_metrics.csv"

    results_df.to_csv(
        output_path,
        index=False,
    )

    elapsed = time.time() - start_time

    print(f"\nMetrics saved to: {output_path}")
    print(f"Total execution time: {elapsed:.2f} seconds")

    print("\nLIGHTGBM EVALUATION COMPLETED")


if __name__ == "__main__":
    warnings.filterwarnings(
        "ignore",
        category=FutureWarning,
    )

    main()
