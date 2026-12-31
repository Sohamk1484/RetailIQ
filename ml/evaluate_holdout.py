
from pathlib import Path
import time

import lightgbm as lgb
import numpy as np
import pandas as pd

from train_model import (
    CATEGORICAL_FEATURES,
    FEATURE_COLUMNS,
    HORIZON,
    calculate_metrics,
    load_feature_data,
    recursive_forecast,
)


PROJECT_DIR = Path(__file__).resolve().parent.parent
REPORT_DIR = PROJECT_DIR / "ml/reports"

HOLDOUT_ORIGIN = pd.Timestamp("2017-07-30")


def main():
    start_time = time.time()

    print("=" * 65)
    print("RETAILIQ - INDEPENDENT FINAL HOLDOUT EVALUATION")
    print("=" * 65)

    df = load_feature_data()

    category_levels = {
        column: df[column].cat.categories
        for column in CATEGORICAL_FEATURES
    }

    training = df.loc[
        (df["date"] <= HOLDOUT_ORIGIN)
        & df["sales"].notna()
    ]

    print("\nTRAINING")
    print(f"Training cutoff: {HOLDOUT_ORIGIN.date()}")
    print(f"Training rows: {len(training):,}")

    X_train = training[FEATURE_COLUMNS].copy()

    y_train = training["sales"].to_numpy(
        dtype=np.float64
    )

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

    print("\nRUNNING RECURSIVE HOLDOUT FORECAST")

    predicted, actual = recursive_forecast(
        model,
        df,
        HOLDOUT_ORIGIN,
        category_levels,
    )

    if len(predicted) != 1782 * HORIZON:
        raise ValueError("Unexpected LightGBM prediction count.")

    if not np.isfinite(actual).all():
        raise ValueError("Holdout actuals contain missing values.")

    if not np.isfinite(predicted).all():
        raise ValueError("LightGBM predictions contain invalid values.")

    # -----------------------------------------------------
    # PREVIOUS-WEEK SEASONAL NAIVE BASELINE
    # -----------------------------------------------------

    print("\nCalculating previous-week baseline...")

    history = df.loc[
        df["date"] <= HOLDOUT_ORIGIN,
        ["date", "store_nbr", "family", "sales"],
    ]

    future = df.loc[
        (df["date"] > HOLDOUT_ORIGIN)
        & (
            df["date"]
            <= HOLDOUT_ORIGIN + pd.Timedelta(days=HORIZON)
        ),
        ["date", "store_nbr", "family"],
    ]

    series_keys = list(
        map(
            tuple,
            future[
                ["store_nbr", "family"]
            ].drop_duplicates().to_numpy(),
        )
    )

    series_index = pd.MultiIndex.from_tuples(
        series_keys,
        names=["store_nbr", "family"],
    )

    history_matrix = history.pivot(
        index="date",
        columns=["store_nbr", "family"],
        values="sales",
    ).sort_index(axis=1)

    history_matrix = history_matrix.reindex(
        columns=series_index
    )

    recent_dates = pd.date_range(
        HOLDOUT_ORIGIN - pd.Timedelta(days=6),
        HOLDOUT_ORIGIN,
        freq="D",
    )

    recent = history_matrix.loc[
        recent_dates
    ].to_numpy(dtype=np.float64)

    if recent.shape != (7, 1782):
        raise ValueError(
            f"Unexpected recent history shape: {recent.shape}"
        )

    if not np.isfinite(recent).all():
        raise ValueError(
            "Missing values in the latest seven historical days."
        )

    baseline_matrix = np.vstack([
        recent[step % 7]
        for step in range(HORIZON)
    ])

    baseline_predictions = baseline_matrix.ravel()

    if len(baseline_predictions) != len(actual):
        raise ValueError(
            "Baseline and LightGBM prediction lengths differ."
        )

    # -----------------------------------------------------
    # FINAL COMPARISON
    # -----------------------------------------------------

    lightgbm_metrics = calculate_metrics(
        actual,
        predicted,
    )

    baseline_metrics = calculate_metrics(
        actual,
        baseline_predictions,
    )

    print("\n" + "=" * 65)
    print("INDEPENDENT HOLDOUT RESULTS")
    print("=" * 65)

    print("Forecast period: 2017-07-31 to 2017-08-15")
    print(f"Evaluated records: {len(actual):,}")

    results = pd.DataFrame([
        {
            "method": "previous_week",
            **baseline_metrics,
        },
        {
            "method": "lightgbm",
            **lightgbm_metrics,
        },
    ])

    print("\n")
    print(
        results.to_string(
            index=False,
            float_format=lambda value: f"{value:,.3f}",
        )
    )

    mae_improvement = (
        (
            baseline_metrics["MAE"]
            - lightgbm_metrics["MAE"]
        )
        / baseline_metrics["MAE"]
        * 100
    )

    rmse_improvement = (
        (
            baseline_metrics["RMSE"]
            - lightgbm_metrics["RMSE"]
        )
        / baseline_metrics["RMSE"]
        * 100
    )

    wape_improvement = (
        baseline_metrics["WAPE_percent"]
        - lightgbm_metrics["WAPE_percent"]
    )

    print("\nIMPROVEMENT OVER PREVIOUS-WEEK BASELINE")
    print(f"MAE improvement: {mae_improvement:.2f}%")
    print(f"RMSE improvement: {rmse_improvement:.2f}%")
    print(f"WAPE improvement: {wape_improvement:.2f} percentage points")

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    output_path = REPORT_DIR / "holdout_metrics.csv"

    results.to_csv(
        output_path,
        index=False,
    )

    print(f"\nReport saved: {output_path}")
    print(f"Execution time: {time.time() - start_time:.2f} seconds")
    print("\nINDEPENDENT HOLDOUT EVALUATION COMPLETED")


if __name__ == "__main__":
    main()
