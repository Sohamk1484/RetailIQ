
from pathlib import Path

import pandas as pd


# --------------------------------------------------
# 1. Project paths and schemas
# --------------------------------------------------

ML_DIR = Path(__file__).resolve().parent
RAW_DATA_DIR = ML_DIR / "data" / "raw"

TRAIN_COLUMNS = {
    "id",
    "date",
    "store_nbr",
    "family",
    "sales",
    "onpromotion",
}

TEST_COLUMNS = {
    "id",
    "date",
    "store_nbr",
    "family",
    "onpromotion",
}

STORE_COLUMNS = {
    "store_nbr",
    "city",
    "state",
    "type",
    "cluster",
}

OIL_COLUMNS = {"date", "dcoilwtico"}

HOLIDAY_COLUMNS = {
    "date",
    "type",
    "locale",
    "locale_name",
    "description",
    "transferred",
}


# --------------------------------------------------
# 2. Validation helper
# --------------------------------------------------

def validate_columns(
    df: pd.DataFrame,
    required_columns: set[str],
    dataset_name: str,
) -> None:
    """Verify that a dataset contains all required columns."""

    missing = required_columns - set(df.columns)

    if missing:
        raise ValueError(
            f"{dataset_name} is missing required columns: "
            f"{sorted(missing)}"
        )


# --------------------------------------------------
# 3. Load training dataset
# --------------------------------------------------

def load_train_data() -> pd.DataFrame:
    """Load historical sales data with memory-efficient types."""

    path = RAW_DATA_DIR / "train.csv"

    df = pd.read_csv(
        path,
        dtype={
            "id": "int32",
            "store_nbr": "int8",
            "family": "category",
            "sales": "float64",
            "onpromotion": "int16",
        },
        parse_dates=["date"],
    )

    validate_columns(df, TRAIN_COLUMNS, "Training dataset")

    if df[list(TRAIN_COLUMNS)].isnull().any().any():
        raise ValueError("Unexpected missing values in training data.")

    if df.duplicated(
        subset=["date", "store_nbr", "family"]
    ).any():
        raise ValueError("Duplicate training time-series keys detected.")

    return df.sort_values(
        ["store_nbr", "family", "date"]
    ).reset_index(drop=True)


# --------------------------------------------------
# 4. Load test dataset
# --------------------------------------------------

def load_test_data(
    family_categories: pd.Index,
) -> pd.DataFrame:
    """Load future prediction records using training categories."""

    path = RAW_DATA_DIR / "test.csv"

    df = pd.read_csv(
        path,
        dtype={
            "id": "int32",
            "store_nbr": "int8",
            "onpromotion": "int16",
        },
        parse_dates=["date"],
    )

    validate_columns(df, TEST_COLUMNS, "Test dataset")

    if df[list(TEST_COLUMNS)].isnull().any().any():
        raise ValueError("Unexpected missing values in test data.")

    df["family"] = pd.Categorical(
        df["family"],
        categories=family_categories,
    )

    if df["family"].isnull().any():
        raise ValueError(
            "Test data contains an unknown product family."
        )

    if df.duplicated(
        subset=["date", "store_nbr", "family"]
    ).any():
        raise ValueError("Duplicate test time-series keys detected.")

    return df.sort_values(
        ["store_nbr", "family", "date"]
    ).reset_index(drop=True)


# --------------------------------------------------
# 5. Load store metadata
# --------------------------------------------------

def load_store_data() -> pd.DataFrame:
    """Load store geographical and classification information."""

    path = RAW_DATA_DIR / "stores.csv"

    df = pd.read_csv(
        path,
        dtype={
            "store_nbr": "int8",
            "city": "category",
            "state": "category",
            "type": "category",
            "cluster": "int8",
        },
    )

    validate_columns(df, STORE_COLUMNS, "Store dataset")

    if df.isnull().any().any():
        raise ValueError("Unexpected missing values in store data.")

    if df["store_nbr"].duplicated().any():
        raise ValueError("Duplicate store identifiers detected.")

    return df.sort_values("store_nbr").reset_index(drop=True)


# --------------------------------------------------
# 6. Load oil prices
# --------------------------------------------------

def load_oil_data() -> pd.DataFrame:
    """Load oil prices without prematurely filling missing values."""

    path = RAW_DATA_DIR / "oil.csv"

    df = pd.read_csv(
        path,
        dtype={"dcoilwtico": "float64"},
        parse_dates=["date"],
    )

    validate_columns(df, OIL_COLUMNS, "Oil dataset")

    if df["date"].duplicated().any():
        raise ValueError("Duplicate oil dates detected.")

    return df.sort_values("date").reset_index(drop=True)


# --------------------------------------------------
# 7. Load holiday and event information
# --------------------------------------------------

def load_holiday_data() -> pd.DataFrame:
    """Load original holiday and event records."""

    path = RAW_DATA_DIR / "holidays_events.csv"

    df = pd.read_csv(
        path,
        dtype={
            "type": "category",
            "locale": "category",
            "locale_name": "category",
            "description": "string",
            "transferred": "bool",
        },
        parse_dates=["date"],
    )

    validate_columns(
        df,
        HOLIDAY_COLUMNS,
        "Holiday dataset",
    )

    if df.isnull().any().any():
        raise ValueError("Unexpected missing values in holiday data.")

    return df.sort_values(
        ["date", "locale", "locale_name"]
    ).reset_index(drop=True)


# --------------------------------------------------
# 8. Load complete forecasting inputs
# --------------------------------------------------

def load_forecasting_data() -> dict[str, pd.DataFrame]:
    """Load and return all core forecasting datasets."""

    train = load_train_data()

    test = load_test_data(
        family_categories=train["family"].cat.categories
    )

    stores = load_store_data()
    oil = load_oil_data()
    holidays = load_holiday_data()

    return {
        "train": train,
        "test": test,
        "stores": stores,
        "oil": oil,
        "holidays": holidays,
    }
