
from pathlib import Path
import time

import lightgbm as lgb
import pandas as pd

from train_model import (
    CATEGORICAL_FEATURES,
    FEATURE_COLUMNS,
    load_feature_data,
)


PROJECT_DIR = Path(__file__).resolve().parent.parent
REPORT_DIR = PROJECT_DIR / "ml/reports"


def main():
    start_time = time.time()

    print("=" * 65)
    print("RETAILIQ - MODEL FEATURE IMPORTANCE ANALYSIS")
    print("=" * 65)

    df = load_feature_data()

    training = df.loc[
        df["sales"].notna()
    ]

    X_train = training[FEATURE_COLUMNS].copy()
    y_train = training["sales"]

    print(f"\nTraining rows: {len(X_train):,}")
    print(f"Model features: {len(FEATURE_COLUMNS)}")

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

    print("\nTraining diagnostic model...")
    model.fit(
        X_train,
        y_train,
        categorical_feature="auto",
    )

    print("Training completed.")

    importance = pd.DataFrame({
        "feature": FEATURE_COLUMNS,
        "gain_importance": model.booster_.feature_importance(
            importance_type="gain"
        ),
        "split_importance": model.booster_.feature_importance(
            importance_type="split"
        ),
    })

    total_gain = importance["gain_importance"].sum()

    importance["gain_percentage"] = (
        importance["gain_importance"] / total_gain * 100
        if total_gain > 0
        else 0
    )

    importance = importance.sort_values(
        "gain_importance",
        ascending=False,
    ).reset_index(drop=True)

    importance.insert(
        0,
        "rank",
        range(1, len(importance) + 1),
    )

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    output_path = REPORT_DIR / "feature_importance.csv"

    importance.to_csv(
        output_path,
        index=False,
    )

    print("\nTOP 20 FEATURES BY GAIN")
    print(
        importance[
            [
                "rank",
                "feature",
                "gain_percentage",
                "split_importance",
            ]
        ].head(20).to_string(
            index=False,
            float_format=lambda value: f"{value:.3f}",
        )
    )

    print("\nFEATURE GROUP CONTRIBUTION")

    feature_groups = {
        "Series identity and store": [
            "store_nbr", "family", "city", "state", "type", "cluster"
        ],
        "Calendar": [
            "day_of_week", "day_of_month", "month",
            "quarter", "year", "day_of_year", "is_weekend"
        ],
        "Historical sales": [
            "sales_lag_1", "sales_lag_7", "sales_lag_14",
            "sales_lag_21", "sales_lag_28",
            "sales_rolling_mean_7", "sales_rolling_mean_14",
            "sales_rolling_mean_28", "sales_rolling_std_7",
            "sales_observation_count_7", "sales_rolling_std_28",
            "sales_observation_count_28"
        ],
        "Promotions": [
            "onpromotion", "is_onpromotion",
            "promotion_item_count_lag_1",
            "promotion_days_previous_7",
            "promotion_days_previous_28",
            "promotion_indicator_lag_1"
        ],
        "Holidays and events": [
            "is_holiday", "is_additional", "is_transfer",
            "is_bridge", "is_event", "is_work_day",
            "is_national", "is_regional", "is_local"
        ],
    }

    group_results = []

    for group_name, columns in feature_groups.items():
        group_gain = importance.loc[
            importance["feature"].isin(columns),
            "gain_importance",
        ].sum()

        group_results.append({
            "feature_group": group_name,
            "gain_importance": group_gain,
            "gain_percentage": (
                group_gain / total_gain * 100
                if total_gain > 0
                else 0
            ),
        })

    group_df = pd.DataFrame(
        group_results
    ).sort_values(
        "gain_percentage",
        ascending=False,
    )

    print(
        group_df.to_string(
            index=False,
            float_format=lambda value: f"{value:.2f}",
        )
    )

    group_path = REPORT_DIR / "feature_group_importance.csv"

    group_df.to_csv(
        group_path,
        index=False,
    )

    print(f"\nFeature report saved: {output_path}")
    print(f"Group report saved: {group_path}")
    print(f"Execution time: {time.time() - start_time:.2f} seconds")
    print("\nFEATURE IMPORTANCE ANALYSIS COMPLETED")


if __name__ == "__main__":
    main()
