
from __future__ import annotations

import time
from pathlib import Path

import numpy as np
import pandas as pd


ML_DIR = Path(__file__).resolve().parent

FEATURE_PATH = (
    ML_DIR / "data" / "processed" / "historical_features.parquet"
)

REPORT_DIR = ML_DIR / "reports"

HORIZON = 16

VALIDATION_ORIGINS = [
    "2017-06-12",
    "2017-06-28",
    "2017-07-14",
]

METHODS = [
    "previous_day",
    "previous_week",
    "rolling_mean_7",
]


def load_sales_matrix() -> pd.DataFrame:
    if not FEATURE_PATH.exists():
        raise FileNotFoundError(
            f"Feature dataset not found: {FEATURE_PATH}"
        )

    df = pd.read_parquet(
        FEATURE_PATH,
        columns=["date", "store_nbr", "family", "sales"],
    )

    df["date"] = pd.to_datetime(df["date"])

    if df.duplicated(
        ["date", "store_nbr", "family"]
    ).any():
        raise ValueError("Duplicate date-store-family records found.")

    matrix = df.pivot(
        index="date",
        columns=["store_nbr", "family"],
        values="sales",
    ).sort_index()

    expected_series = 54 * 33

    if matrix.shape[1] != expected_series:
        raise ValueError(
            f"Expected {expected_series} series, "
            f"received {matrix.shape[1]}."
        )

    expected_dates = pd.date_range(
        matrix.index.min(),
        matrix.index.max(),
        freq="D",
    )

    if not matrix.index.equals(expected_dates):
        raise ValueError("Historical calendar is not continuous.")

    return matrix


def forecast_baselines(
    history: np.ndarray,
    horizon: int,
) -> dict[str, np.ndarray]:

    if history.ndim != 2:
        raise ValueError("History must be two-dimensional.")

    if history.shape[0] < 7:
        raise ValueError("At least seven historical days are required.")

    recent = history[-7:]

    if not np.isfinite(recent).all():
        raise ValueError(
            "Missing values found in the latest seven historical days."
        )

    n_series = history.shape[1]

    previous_day = np.repeat(
        history[-1:, :],
        horizon,
        axis=0,
    )

    previous_week = np.empty(
        (horizon, n_series),
        dtype=np.float64,
    )

    for step in range(horizon):
        if step < 7:
            previous_week[step] = history[-7 + step]
        else:
            previous_week[step] = previous_week[step - 7]

    rolling_mean = np.empty(
        (horizon, n_series),
        dtype=np.float64,
    )

    rolling_window = recent.copy()

    for step in range(horizon):
        prediction = rolling_window.mean(axis=0)

        rolling_mean[step] = prediction

        rolling_window = np.concatenate(
            [rolling_window[1:], prediction[np.newaxis, :]],
            axis=0,
        )

    return {
        "previous_day": previous_day,
        "previous_week": previous_week,
        "rolling_mean_7": rolling_mean,
    }


def calculate_metrics(
    actual: np.ndarray,
    predicted: np.ndarray,
) -> dict[str, float]:

    errors = actual - predicted

    mae = np.mean(np.abs(errors))
    rmse = np.sqrt(np.mean(errors ** 2))

    total_actual = np.sum(actual)

    wape = (
        np.sum(np.abs(errors)) / total_actual * 100
        if total_actual > 0
        else np.nan
    )

    return {
        "mae": float(mae),
        "rmse": float(rmse),
        "wape_percent": float(wape),
        "records": int(actual.size),
    }


def evaluate() -> pd.DataFrame:

    start_time = time.perf_counter()

    print("=" * 65)
    print("RETAILIQ - BASELINE FORECAST EVALUATION")
    print("=" * 65)

    print("\n1. Loading historical sales matrix...")

    sales = load_sales_matrix()

    print(f"Dates: {len(sales):,}")
    print(f"Store-family series: {sales.shape[1]:,}")

    results = []

    pooled_actual = []
    pooled_predictions = {
        method: [] for method in METHODS
    }

    print("\n2. Evaluating chronological forecast origins...")

    previous_forecast_end = None

    for fold, origin_text in enumerate(
        VALIDATION_ORIGINS,
        start=1,
    ):

        origin = pd.Timestamp(origin_text)

        forecast_dates = pd.date_range(
            origin + pd.Timedelta(days=1),
            periods=HORIZON,
            freq="D",
        )

        if origin not in sales.index:
            raise ValueError(
                f"Forecast origin missing: {origin.date()}"
            )

        if not forecast_dates.isin(sales.index).all():
            raise ValueError(
                f"Actual validation dates unavailable for "
                f"origin {origin.date()}."
            )

        if (
            previous_forecast_end is not None
            and forecast_dates[0] <= previous_forecast_end
        ):
            raise ValueError("Validation windows overlap.")

        previous_forecast_end = forecast_dates[-1]

        history = sales.loc[
            sales.index <= origin
        ].to_numpy(dtype=np.float64)

        actual = sales.loc[
            forecast_dates
        ].to_numpy(dtype=np.float64)

        if not np.isfinite(actual).all():
            raise ValueError(
                f"Missing actual sales in validation window "
                f"starting {forecast_dates[0].date()}."
            )

        predictions = forecast_baselines(
            history,
            HORIZON,
        )

        print(
            f"\nFold {fold}: {forecast_dates[0].date()} "
            f"-> {forecast_dates[-1].date()}"
        )

        for method in METHODS:

            predicted = predictions[method]

            metrics = calculate_metrics(
                actual,
                predicted,
            )

            results.append({
                "evaluation": f"validation_fold_{fold}",
                "method": method,
                "forecast_origin": origin.date().isoformat(),
                "forecast_start": forecast_dates[0].date().isoformat(),
                "forecast_end": forecast_dates[-1].date().isoformat(),
                **metrics,
            })

            print(
                f"{method:18s} "
                f"MAE: {metrics['mae']:,.3f} | "
                f"RMSE: {metrics['rmse']:,.3f} | "
                f"WAPE: {metrics['wape_percent']:.2f}%"
            )

        pooled_actual.append(actual)

        for method in METHODS:
            pooled_predictions[method].append(
                predictions[method]
            )

    print("\n3. Calculating pooled validation metrics...")

    all_actual = np.concatenate(
        pooled_actual,
        axis=0,
    )

    for method in METHODS:

        all_predictions = np.concatenate(
            pooled_predictions[method],
            axis=0,
        )

        metrics = calculate_metrics(
            all_actual,
            all_predictions,
        )

        results.append({
            "evaluation": "validation_pooled",
            "method": method,
            "forecast_origin": "multiple",
            "forecast_start": "multiple",
            "forecast_end": "multiple",
            **metrics,
        })

    result_df = pd.DataFrame(results)

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    output_path = REPORT_DIR / "baseline_metrics.csv"

    result_df.to_csv(
        output_path,
        index=False,
    )

    print("\n" + "=" * 65)
    print("POOLED VALIDATION RESULTS")
    print("=" * 65)

    pooled = result_df[
        result_df["evaluation"] == "validation_pooled"
    ].sort_values("mae")

    print(
        pooled[
            ["method", "mae", "rmse", "wape_percent"]
        ].to_string(index=False)
    )

    print("\n4. Evaluation completed.")

    elapsed = time.perf_counter() - start_time

    print(f"Report saved: {output_path}")
    print(f"Execution time: {elapsed:.2f} seconds")

    print("\nSUCCESS: Baseline evaluation completed.")

    return result_df


if __name__ == "__main__":
    evaluate()
