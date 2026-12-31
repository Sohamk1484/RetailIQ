from __future__ import annotations

import pandas as pd


HOLIDAY_FEATURE_COLUMNS = [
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


def build_store_holiday_features(
    stores: pd.DataFrame,
    holidays: pd.DataFrame,
) -> pd.DataFrame:
    """Map effective holidays and events to applicable stores."""

    store_columns = ["store_nbr", "city", "state"]
    holiday_columns = [
        "date", "type", "locale", "locale_name", "transferred"
    ]

    missing_stores = set(store_columns) - set(stores.columns)
    missing_holidays = set(holiday_columns) - set(holidays.columns)

    if missing_stores:
        raise ValueError(
            f"Store data is missing columns: {sorted(missing_stores)}"
        )

    if missing_holidays:
        raise ValueError(
            f"Holiday data is missing columns: {sorted(missing_holidays)}"
        )

    if stores["store_nbr"].duplicated().any():
        raise ValueError("Duplicate store metadata detected.")

    store_data = stores[store_columns].copy()
    holiday_data = holidays[holiday_columns].copy()

    store_data["city"] = store_data["city"].astype("string")
    store_data["state"] = store_data["state"].astype("string")

    for column in ["type", "locale", "locale_name"]:
        holiday_data[column] = holiday_data[column].astype("string")

    store_data["city"] = store_data["city"].str.strip()
    store_data["state"] = store_data["state"].str.strip()
    holiday_data["locale_name"] = (
        holiday_data["locale_name"].str.strip()
    )

    store_data["city"] = store_data["city"].str.casefold()
    store_data["state"] = store_data["state"].str.casefold()
    holiday_data["locale_name"] = (
        holiday_data["locale_name"].str.casefold()
    )

    holiday_data["date"] = pd.to_datetime(holiday_data["date"])

    # Exclude transferred original holidays.
    effective = holiday_data.loc[
        holiday_data["transferred"].eq(False)
    ].copy()

    # Match every effective holiday against store geography.
    mapped = effective.merge(
        store_data,
        how="cross",
    )

    national = mapped["locale"].eq("National")
    regional = (
        mapped["locale"].eq("Regional")
        & mapped["locale_name"].eq(mapped["state"])
    )
    local = (
        mapped["locale"].eq("Local")
        & mapped["locale_name"].eq(mapped["city"])
    )

    mapped = mapped.loc[national | regional | local].copy()

    mapped["is_holiday"] = (
        mapped["type"]
        .isin(["Holiday", "Additional", "Transfer", "Bridge"])
        .astype("int8")
    )

    mapped["is_additional"] = (
        mapped["type"].eq("Additional").astype("int8")
    )
    mapped["is_transfer"] = (
        mapped["type"].eq("Transfer").astype("int8")
    )
    mapped["is_bridge"] = (
        mapped["type"].eq("Bridge").astype("int8")
    )
    mapped["is_event"] = (
        mapped["type"].eq("Event").astype("int8")
    )
    mapped["is_work_day"] = (
        mapped["type"].eq("Work Day").astype("int8")
    )
    mapped["is_national"] = national.loc[mapped.index].astype("int8")
    mapped["is_regional"] = regional.loc[mapped.index].astype("int8")
    mapped["is_local"] = local.loc[mapped.index].astype("int8")

    result = (
        mapped.groupby(
            ["date", "store_nbr"],
            as_index=False,
            observed=True,
        )[HOLIDAY_FEATURE_COLUMNS]
        .max()
    )

    if result.duplicated(["date", "store_nbr"]).any():
        raise ValueError("Duplicate store-date holiday records found.")

    return result


def add_holiday_features(
    df: pd.DataFrame,
    stores: pd.DataFrame,
    holidays: pd.DataFrame,
) -> pd.DataFrame:
    """Merge store-specific holiday features into a forecasting panel."""

    required = {"date", "store_nbr"}
    missing = required - set(df.columns)

    if missing:
        raise ValueError(
            f"Forecasting panel is missing columns: {sorted(missing)}"
        )

    result = df.copy()
    result["date"] = pd.to_datetime(result["date"])

    if result.duplicated(["date", "store_nbr", "family"]).any():
        raise ValueError("Duplicate forecasting panel records found.")

    store_holidays = build_store_holiday_features(stores, holidays)

    result = result.merge(
        store_holidays,
        on=["date", "store_nbr"],
        how="left",
        validate="many_to_one",
    )

    result[HOLIDAY_FEATURE_COLUMNS] = (
        result[HOLIDAY_FEATURE_COLUMNS]
        .fillna(0)
        .astype("int8")
    )

    return result
