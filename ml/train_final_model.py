
import json
import time
from pathlib import Path

import joblib
import lightgbm as lgb
import numpy as np

from train_model import (
    CATEGORICAL_FEATURES,
    FEATURE_COLUMNS,
    load_feature_data,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_DIR = PROJECT_ROOT / "ml" / "artifacts"

MODEL_PATH = ARTIFACT_DIR / "retailiq_lightgbm_model.joblib"
METADATA_PATH = ARTIFACT_DIR / "model_metadata.json"

MODEL_PARAMETERS = {
    "objective": "regression_l1",
    "n_estimators": 300,
    "learning_rate": 0.05,
    "num_leaves": 31,
    "max_bin": 127,
    "min_child_samples": 100,
    "subsample": 0.8,
    "subsample_freq": 1,
    "colsample_bytree": 0.8,
    "reg_lambda": 1.0,
    "random_state": 42,
    "n_jobs": -1,
    "verbosity": -1,
}


def main():
    start_time = time.time()

    print("=" * 65)
    print("RETAILIQ - FINAL PRODUCTION MODEL TRAINING")
    print("=" * 65)

    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)

    print("\nLoading historical feature dataset...")

    df = load_feature_data()

    if df.empty:
        raise ValueError("Historical feature dataset is empty.")

    missing_features = [
        feature for feature in FEATURE_COLUMNS
        if feature not in df.columns
    ]

    if missing_features:
        raise ValueError(
            f"Missing model features: {missing_features}"
        )

    training = df.loc[
        df["sales"].notna()
    ].copy()

    if training.empty:
        raise ValueError("No valid training observations found.")

    if not np.isfinite(
        training["sales"].to_numpy(dtype=np.float64)
    ).all():
        raise ValueError("Non-finite sales targets detected.")

    # LightGBM supports NaN values in numerical features.
    # Preserve intentional missing historical and rolling features.
    numeric_features = training[FEATURE_COLUMNS].select_dtypes(
        include=[np.number]
    )

    if np.isinf(
        numeric_features.to_numpy(dtype=np.float64)
    ).any():
        raise ValueError(
            "Infinite values detected in numerical model features."
        )

    training_start = training["date"].min()
    training_end = training["date"].max()

    print(f"Training rows: {len(training):,}")
    print(f"Training start: {training_start.date()}")
    print(f"Training end: {training_end.date()}")
    print(f"Model features: {len(FEATURE_COLUMNS)}")
    print(f"Categorical features: {len(CATEGORICAL_FEATURES)}")

    print("\nPreserving native missing feature values...")

    missing_counts = (
        training[FEATURE_COLUMNS]
        .isna()
        .sum()
    )

    print(
        "Features containing missing values:",
        int((missing_counts > 0).sum()),
    )

    print(
        "Total missing feature cells:",
        int(missing_counts.sum()),
    )

    print("\nTraining final LightGBM model...")

    model = lgb.LGBMRegressor(**MODEL_PARAMETERS)

    model.fit(
        training[FEATURE_COLUMNS],
        training["sales"],
        categorical_feature="auto",
    )

    print("\nValidating trained model...")

    if list(model.feature_name_) != list(FEATURE_COLUMNS):
        raise ValueError(
            "Trained model feature order does not match "
            "the configured feature order."
        )

    if not hasattr(model, "booster_"):
        raise ValueError("Trained LightGBM booster is unavailable.")

    print("\nSaving model artifact...")

    joblib.dump(
        model,
        MODEL_PATH,
        compress=3,
    )

    metadata = {
        "project": "RetailIQ",
        "model_name": "LightGBM L1 Regression",
        "training_rows": int(len(training)),
        "training_start": str(training_start.date()),
        "training_end": str(training_end.date()),
        "feature_count": len(FEATURE_COLUMNS),
        "features": list(FEATURE_COLUMNS),
        "categorical_features": list(CATEGORICAL_FEATURES),
        "forecast_horizon_days": 16,
        "forecast_strategy": "Recursive multi-step forecasting",
        "target": "sales",
        "missing_feature_handling": (
            "Native LightGBM handling; intentional missing "
            "historical and rolling features preserved."
        ),
        "model_parameters": MODEL_PARAMETERS,
        "validation_reference": {
            "validation_mae": 62.872,
            "validation_rmse": 253.548,
            "validation_wape_percent": 13.26,
            "holdout_mae": 79.471,
            "holdout_rmse": 267.923,
            "holdout_wape_percent": 17.012,
            "holdout_period": "2017-07-31 to 2017-08-15",
        },
    }

    with open(METADATA_PATH, "w", encoding="utf-8") as file:
        json.dump(
            metadata,
            file,
            indent=4,
        )

    print("\nVerifying saved model...")

    loaded_model = joblib.load(MODEL_PATH)

    if list(loaded_model.feature_name_) != list(FEATURE_COLUMNS):
        raise ValueError("Saved model feature verification failed.")

    if loaded_model.n_features_in_ != len(FEATURE_COLUMNS):
        raise ValueError("Saved model feature count is incorrect.")

    model_size_mb = MODEL_PATH.stat().st_size / (1024 ** 2)
    metadata_size_kb = METADATA_PATH.stat().st_size / 1024

    elapsed = time.time() - start_time

    print("\n" + "=" * 65)
    print("FINAL MODEL TRAINING COMPLETED")
    print("=" * 65)

    print(f"Training rows: {len(training):,}")
    print(
        f"Training period: {training_start.date()} "
        f"to {training_end.date()}"
    )
    print(f"Features: {len(FEATURE_COLUMNS)}")
    print(f"Model size: {model_size_mb:.2f} MB")
    print(f"Metadata size: {metadata_size_kb:.2f} KB")
    print(f"Execution time: {elapsed:.2f} seconds")

    print(f"\nModel: {MODEL_PATH}")
    print(f"Metadata: {METADATA_PATH}")

    print("\nSUCCESS: Final production model saved and verified.")


if __name__ == "__main__":
    main()
