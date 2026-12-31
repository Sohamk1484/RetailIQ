
from __future__ import annotations

import pandas as pd

from holiday_features import add_holiday_features


SERIES_KEYS = ["store_nbr", "family"]


def build_calendar_panel(train: pd.DataFrame) -> pd.DataFrame:
    """Create a complete daily panel while preserving missing observations."""

    required_columns = {
        "date", "store_nbr", "family", "sales", "onpromotion"
    }

    missing = required_columns - set(train.columns)

    if missing:
        raise ValueError(
            f"Training data is missing columns: {sorted(missing)}"
        )

    if train.duplicated(
        subset=["date", "store_nbr", "family"]
    ).any():
        raise ValueError("Duplicate store-family-date records found.")

    dates = pd.date_range(
        train["date"].min(),
        train["date"].max(),
        freq="D",
    )

    complete_index = pd.MultiIndex.from_product(
        [
            sorted(train["store_nbr"].unique()),
            train["family"].cat.categories,
            dates,
        ],
        names=["store_nbr", "family", "date"],
    )

    historical = train.set_index(
        ["store_nbr", "family", "date"]
    )

    panel = historical.reindex(complete_index).reset_index()

    panel["family"] = pd.Categorical(
        panel["family"],
        categories=train["family"].cat.categories,
    )

    return panel.sort_values(
        SERIES_KEYS + ["date"]
    ).reset_index(drop=True)


def add_calendar_features(panel: pd.DataFrame) -> pd.DataFrame:
    """Generate calendar features from prediction dates."""

    df = panel.copy()
    dates = df["date"].dt

    df["day_of_week"] = dates.dayofweek.astype("int8")
    df["day_of_month"] = dates.day.astype("int8")
    df["month"] = dates.month.astype("int8")
    df["quarter"] = dates.quarter.astype("int8")
    df["year"] = dates.year.astype("int16")
    df["day_of_year"] = dates.dayofyear.astype("int16")
    df["is_weekend"] = (df["day_of_week"] >= 5).astype("int8")

    return df


def add_lag_features(panel: pd.DataFrame) -> pd.DataFrame:
    """Calculate exact calendar-day sales lags."""

    df = panel.copy()

    grouped_sales = df.groupby(
        SERIES_KEYS,
        observed=True,
        sort=False,
    )["sales"]

    for lag in [1, 7, 14, 21, 28]:
        df[f"sales_lag_{lag}"] = grouped_sales.shift(lag)

    return df


def add_rolling_features(panel: pd.DataFrame) -> pd.DataFrame:
    """Calculate rolling statistics using only prior calendar days."""

    df = panel.copy()

    grouped_sales = df.groupby(
        SERIES_KEYS,
        observed=True,
        sort=False,
    )["sales"]

    previous_sales = grouped_sales.shift(1)

    previous_groups = previous_sales.groupby(
        [df["store_nbr"], df["family"]],
        observed=True,
        sort=False,
    )

    for window in [7, 14, 28]:
        df[f"sales_rolling_mean_{window}"] = (
            previous_groups.transform(
                lambda values: values.rolling(
                    window=window,
                    min_periods=1,
                ).mean()
            )
        )

    for window in [7, 28]:
        df[f"sales_rolling_std_{window}"] = (
            previous_groups.transform(
                lambda values: values.rolling(
                    window=window,
                    min_periods=2,
                ).std()
            )
        )

        df[f"sales_observation_count_{window}"] = (
            previous_groups.transform(
                lambda values: values.rolling(
                    window=window,
                    min_periods=1,
                ).count()
            ).astype("int8")
        )

    return df


def add_store_features(
    panel: pd.DataFrame,
    stores: pd.DataFrame,
) -> pd.DataFrame:
    """Attach store geography and classification."""

    metadata_columns = [
        "store_nbr", "city", "state", "type", "cluster"
    ]

    missing = set(metadata_columns) - set(stores.columns)

    if missing:
        raise ValueError(
            f"Store metadata is missing columns: {sorted(missing)}"
        )

    if stores["store_nbr"].duplicated().any():
        raise ValueError("Duplicate store metadata detected.")

    df = panel.merge(
        stores[metadata_columns],
        on="store_nbr",
        how="left",
        validate="many_to_one",
    )

    if df["city"].isna().any():
        raise ValueError("Some records have no matching store metadata.")

    return df


def add_promotion_features(panel: pd.DataFrame) -> pd.DataFrame:
    """Add current and historical promotion indicators."""

    df = panel.copy()

    if "onpromotion" not in df.columns:
        raise ValueError("The onpromotion column is required.")

    # Binary indicator: was at least one item promoted?
    df["is_onpromotion"] = (
        df["onpromotion"].gt(0).astype("float32")
    )

    df.loc[
        df["onpromotion"].isna(),
        "is_onpromotion",
    ] = float("nan")

    # Preserve the actual number of promoted items separately.
    grouped_count = df.groupby(
        SERIES_KEYS,
        observed=True,
        sort=False,
    )["onpromotion"]

    df["promotion_item_count_lag_1"] = grouped_count.shift(1)

    # Historical promotion-day indicators.
    grouped_indicator = df.groupby(
        SERIES_KEYS,
        observed=True,
        sort=False,
    )["is_onpromotion"]

    previous_indicator = grouped_indicator.shift(1)

    previous_groups = previous_indicator.groupby(
        [df["store_nbr"], df["family"]],
        observed=True,
        sort=False,
    )

    for window in [7, 28]:
        df[f"promotion_days_previous_{window}"] = (
            previous_groups.transform(
                lambda values: values.rolling(
                    window=window,
                    min_periods=1,
                ).sum()
            )
        )

    df["promotion_indicator_lag_1"] = previous_indicator

    return df


def prepare_historical_calendar(
    train: pd.DataFrame,
) -> pd.DataFrame:
    """Build the calendar-complete historical panel."""

    panel = build_calendar_panel(train)
    return add_calendar_features(panel)


def build_historical_features(
    train: pd.DataFrame,
    stores: pd.DataFrame,
    holidays: pd.DataFrame,
) -> pd.DataFrame:
    """Generate the complete historical forecasting feature set."""

    panel = prepare_historical_calendar(train)
    panel = add_lag_features(panel)
    panel = add_rolling_features(panel)
    panel = add_store_features(panel, stores)
    panel = add_promotion_features(panel)
    panel = add_holiday_features(panel, stores, holidays)

    return panel
