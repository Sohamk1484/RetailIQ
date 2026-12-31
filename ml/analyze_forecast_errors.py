
from pathlib import Path

import numpy as np
import pandas as pd
import lightgbm as lgb

from train_model import (
    CATEGORICAL_FEATURES,
    FEATURE_COLUMNS,
    HORIZON,
    load_feature_data,
    recursive_forecast,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]
REPORT_DIR = PROJECT_ROOT / "ml" / "reports"

HOLDOUT_ORIGIN = pd.Timestamp("2017-07-30")
EXPECTED_ROWS = 28_512
EXPECTED_SERIES_PER_DAY = 1_782


def calculate_group_metrics(group, group_columns):
    records = []

    for keys, subset in group.groupby(
        group_columns,
        observed=True,
        sort=True,
    ):
        if not isinstance(keys, tuple):
            keys = (keys,)

        actual = subset["actual"].to_numpy(dtype=np.float64)
        predicted = subset["prediction"].to_numpy(dtype=np.float64)

        errors = predicted - actual

        absolute_error = np.abs(errors)
        denominator = np.abs(actual).sum()

        result = {
            column: value
            for column, value in zip(group_columns, keys)
        }

        result.update(
            {
                "records": len(subset),
                "MAE": absolute_error.mean(),
                "RMSE": np.sqrt(np.mean(errors ** 2)),
                "WAPE_percent": (
                    absolute_error.sum() / denominator * 100
                    if denominator > 0
                    else np.nan
                ),
                "actual_sales": actual.sum(),
                "predicted_sales": predicted.sum(),
            }
        )

        records.append(result)

    return pd.DataFrame(records)


def main():
    print("=" * 65)
    print("RETAILIQ - FORECAST ERROR ANALYSIS")
    print("=" * 65)

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    print("\nLoading historical feature dataset...")

    df = load_feature_data()

    category_levels = {
        column: df[column].cat.categories
        for column in CATEGORICAL_FEATURES
    }

    training = df[
        (df["date"] <= HOLDOUT_ORIGIN)
        & df["sales"].notna()
    ].copy()

    print(f"Training rows: {len(training):,}")

    print("\nTraining LightGBM model...")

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

    model.fit(
        training[FEATURE_COLUMNS],
        training["sales"],
        categorical_feature="auto",
    )

    print("\nGenerating recursive holdout predictions...")

    predictions, actuals = recursive_forecast(
        model,
        df,
        HOLDOUT_ORIGIN,
        category_levels,
    )

    forecast_end = HOLDOUT_ORIGIN + pd.Timedelta(days=HORIZON)

    metadata = df.loc[
        (df["date"] > HOLDOUT_ORIGIN)
        & (df["date"] <= forecast_end),
        ["date", "store_nbr", "family"],
    ].copy()

    metadata = metadata.reset_index(drop=True)

    if len(predictions) != EXPECTED_ROWS:
        raise ValueError(
            f"Expected {EXPECTED_ROWS:,} predictions, "
            f"received {len(predictions):,}."
        )

    if len(actuals) != EXPECTED_ROWS or len(metadata) != EXPECTED_ROWS:
        raise ValueError("Prediction, actual and metadata lengths do not match.")

    if metadata["date"].nunique() != HORIZON:
        raise ValueError("Unexpected number of forecast dates.")

    rows_per_day = metadata.groupby("date", observed=True).size()

    if not (rows_per_day == EXPECTED_SERIES_PER_DAY).all():
        raise ValueError("Unexpected number of store-family records per day.")

    if not np.isfinite(predictions).all():
        raise ValueError("Non-finite predictions detected.")

    if not np.isfinite(actuals).all():
        raise ValueError("Non-finite actual values detected.")

    results = metadata.copy()

    results["horizon_day"] = (
        results["date"] - HOLDOUT_ORIGIN
    ).dt.days

    results["actual"] = actuals
    results["prediction"] = predictions
    results["error"] = predictions - actuals
    results["absolute_error"] = np.abs(results["error"])

    results["absolute_percentage_error"] = np.where(
        results["actual"] != 0,
        results["absolute_error"] / np.abs(results["actual"]) * 100,
        np.nan,
    )

    results["family"] = results["family"].astype("string")

    predictions_path = REPORT_DIR / "holdout_predictions.csv"

    results.to_csv(predictions_path, index=False)

    print(f"Saved individual predictions: {predictions_path}")

    print("\nCalculating forecast-horizon metrics...")

    horizon_metrics = calculate_group_metrics(
        results,
        ["horizon_day"],
    )

    horizon_path = REPORT_DIR / "forecast_horizon_errors.csv"

    horizon_metrics.to_csv(horizon_path, index=False)

    print("\nFORECAST HORIZON RESULTS")
    print(
        horizon_metrics[
            ["horizon_day", "records", "MAE", "RMSE", "WAPE_percent"]
        ].to_string(index=False)
    )

    print("\nCalculating product-family metrics...")

    family_metrics = calculate_group_metrics(
        results,
        ["family"],
    ).sort_values("MAE", ascending=False)

    family_path = REPORT_DIR / "product_family_errors.csv"

    family_metrics.to_csv(family_path, index=False)

    print("\nPRODUCT FAMILY RESULTS (highest MAE first)")
    print(
        family_metrics[
            ["family", "records", "MAE", "RMSE", "WAPE_percent"]
        ].to_string(index=False)
    )

    print("\nCalculating family-by-horizon metrics...")

    family_horizon_metrics = calculate_group_metrics(
        results,
        ["family", "horizon_day"],
    )

    family_horizon_path = (
        REPORT_DIR / "product_family_horizon_errors.csv"
    )

    family_horizon_metrics.to_csv(
        family_horizon_path,
        index=False,
    )

    print("\nOVERALL HOLDOUT CHECK")

    errors = predictions - actuals

    overall_mae = np.mean(np.abs(errors))
    overall_rmse = np.sqrt(np.mean(errors ** 2))
    overall_wape = (
        np.sum(np.abs(errors)) / np.sum(np.abs(actuals)) * 100
    )

    print(f"Records: {len(results):,}")
    print(f"MAE: {overall_mae:.3f}")
    print(f"RMSE: {overall_rmse:.3f}")
    print(f"WAPE: {overall_wape:.3f}%")

    print("\nREPORTS SAVED")
    print(f"1. {predictions_path}")
    print(f"2. {horizon_path}")
    print(f"3. {family_path}")
    print(f"4. {family_horizon_path}")

    print("\nFORECAST ERROR ANALYSIS COMPLETED")


if __name__ == "__main__":
    main()
