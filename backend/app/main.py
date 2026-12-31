
import csv
import sqlite3
from collections import defaultdict
from datetime import date
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware


# --------------------------------------------------
# Configuration
# --------------------------------------------------

APP_VERSION = "1.1.0"

BACKEND_ROOT = Path(__file__).resolve().parents[1]

FORECAST_FILE = BACKEND_ROOT / "data" / "forecast.csv"
DATABASE_FILE = BACKEND_ROOT / "data" / "retailiq_analytics.db"

REQUIRED_COLUMNS = {
    "id",
    "date",
    "store_nbr",
    "family",
    "predicted_sales",
}


# --------------------------------------------------
# SQLite read-only query helper
# --------------------------------------------------

def query_database(sql, parameters=()):
    if not DATABASE_FILE.exists():
        raise RuntimeError(
            f"Analytics database not found: {DATABASE_FILE}"
        )

    database_uri = (
        DATABASE_FILE.resolve().as_uri() + "?mode=ro"
    )

    connection = sqlite3.connect(
        database_uri,
        uri=True,
    )

    connection.row_factory = sqlite3.Row

    try:
        rows = connection.execute(
            sql,
            parameters,
        ).fetchall()

        return [dict(row) for row in rows]

    finally:
        connection.close()


# --------------------------------------------------
# Load and validate forecast data
# --------------------------------------------------

def load_forecasts():
    if not FORECAST_FILE.exists():
        raise FileNotFoundError(
            f"Forecast dataset not found: {FORECAST_FILE}"
        )

    records = []
    seen_keys = set()

    with FORECAST_FILE.open(
        "r",
        encoding="utf-8",
        newline="",
    ) as file:

        reader = csv.DictReader(file)

        if not REQUIRED_COLUMNS.issubset(
            reader.fieldnames or []
        ):
            raise ValueError(
                "Forecast CSV is missing required columns."
            )

        for row in reader:
            forecast_date = date.fromisoformat(row["date"])
            store_nbr = int(row["store_nbr"])
            family = row["family"].strip()
            predicted_sales = float(row["predicted_sales"])

            if not family:
                raise ValueError("Empty product family found.")

            if predicted_sales < 0:
                raise ValueError("Negative forecast value found.")

            key = (forecast_date, store_nbr, family)

            if key in seen_keys:
                raise ValueError(
                    f"Duplicate forecast record found: {key}"
                )

            seen_keys.add(key)

            records.append({
                "id": int(row["id"]),
                "date": forecast_date,
                "store_nbr": store_nbr,
                "family": family,
                "predicted_sales": predicted_sales,
            })

    if not records:
        raise ValueError("Forecast dataset is empty.")

    records.sort(
        key=lambda item: (
            item["date"],
            item["store_nbr"],
            item["family"],
        )
    )

    return records


FORECASTS = load_forecasts()

DATES = sorted({row["date"] for row in FORECASTS})
STORES = sorted({row["store_nbr"] for row in FORECASTS})
FAMILIES = sorted({row["family"] for row in FORECASTS})


# --------------------------------------------------
# Precompute forecast analytics
# --------------------------------------------------

DAILY_TOTALS = defaultdict(float)
STORE_TOTALS = defaultdict(float)
FAMILY_TOTALS = defaultdict(float)

for row in FORECASTS:
    value = row["predicted_sales"]

    DAILY_TOTALS[row["date"]] += value
    STORE_TOTALS[row["store_nbr"]] += value
    FAMILY_TOTALS[row["family"]] += value

TOTAL_PREDICTED_SALES = sum(
    row["predicted_sales"] for row in FORECASTS
)


# --------------------------------------------------
# FastAPI application
# --------------------------------------------------

app = FastAPI(
    title="RetailIQ API",
    description=(
        "Retail sales forecasting and business analytics API "
        "powered by LightGBM and SQLite."
    ),
    version=APP_VERSION,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET"],
    allow_headers=["*"],
)


# --------------------------------------------------
# Root and health endpoints
# --------------------------------------------------

@app.get("/")
def root():
    return {
        "message": "Welcome to RetailIQ API",
        "version": APP_VERSION,
        "documentation": "/docs",
        "health": "/health",
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "service": "RetailIQ API",
        "forecast_records": len(FORECASTS),
        "forecast_data_loaded": True,
        "analytics_database_exists": DATABASE_FILE.exists(),
    }


# --------------------------------------------------
# Dataset metadata
# --------------------------------------------------

@app.get("/api/v1/metadata")
def get_metadata():
    return {
        "project": "RetailIQ",
        "version": APP_VERSION,
        "dataset": {
            "records": len(FORECASTS),
            "stores": len(STORES),
            "product_families": len(FAMILIES),
            "forecast_days": len(DATES),
            "start_date": DATES[0].isoformat(),
            "end_date": DATES[-1].isoformat(),
            "measure": "units",
        },
        "forecasting": {
            "model": "LightGBM",
            "strategy": "Recursive multi-step forecasting",
            "horizon_days": len(DATES),
            "validation_mae": 62.872,
            "validation_rmse": 253.548,
            "validation_wape_percent": 13.26,
            "holdout_mae": 79.471,
            "holdout_rmse": 267.923,
            "holdout_wape_percent": 17.012,
        },
        "available_stores": STORES,
        "available_families": FAMILIES,
        "analytics_database": DATABASE_FILE.exists(),
    }


# --------------------------------------------------
# Forecast endpoint
# --------------------------------------------------

@app.get("/api/v1/forecast")
def get_forecast(
    store_nbr: int | None = Query(default=None, ge=1),
    family: str | None = Query(default=None),
    horizon: int = Query(default=16, ge=1, le=16),
):
    if store_nbr is not None and store_nbr not in STORES:
        raise HTTPException(
            status_code=404,
            detail="Store not found.",
        )

    if family is not None and family not in FAMILIES:
        raise HTTPException(
            status_code=404,
            detail="Product family not found.",
        )

    selected_dates = set(DATES[:horizon])

    results = [
        {
            "id": row["id"],
            "date": row["date"].isoformat(),
            "store_nbr": row["store_nbr"],
            "family": row["family"],
            "predicted_sales": round(
                row["predicted_sales"], 2
            ),
        }
        for row in FORECASTS
        if row["date"] in selected_dates
        and (
            store_nbr is None
            or row["store_nbr"] == store_nbr
        )
        and (
            family is None
            or row["family"] == family
        )
    ]

    return {
        "filters": {
            "store_nbr": store_nbr,
            "family": family,
            "horizon_days": horizon,
        },
        "count": len(results),
        "forecasts": results,
    }


# --------------------------------------------------
# Forecast overview
# --------------------------------------------------

@app.get("/api/v1/analytics/overview")
def get_overview():
    daily_sales = [
        {
            "date": day.isoformat(),
            "predicted_sales": round(
                DAILY_TOTALS[day], 2
            ),
        }
        for day in DATES
    ]

    return {
        "total_predicted_sales": round(
            TOTAL_PREDICTED_SALES, 2
        ),
        "average_daily_sales": round(
            TOTAL_PREDICTED_SALES / len(DATES), 2
        ),
        "forecast_days": len(DATES),
        "store_count": len(STORES),
        "product_family_count": len(FAMILIES),
        "daily_sales": daily_sales,
    }


# --------------------------------------------------
# Forecast store analytics
# --------------------------------------------------

@app.get("/api/v1/analytics/stores")
def get_store_analytics():
    results = [
        {
            "store_nbr": store,
            "predicted_sales": round(
                STORE_TOTALS[store], 2
            ),
        }
        for store in STORES
    ]

    results.sort(
        key=lambda item: item["predicted_sales"],
        reverse=True,
    )

    return {
        "count": len(results),
        "stores": results,
    }


# --------------------------------------------------
# Forecast product-family analytics
# --------------------------------------------------

@app.get("/api/v1/analytics/families")
def get_family_analytics():
    results = [
        {
            "family": family,
            "predicted_sales": round(
                FAMILY_TOTALS[family], 2
            ),
        }
        for family in FAMILIES
    ]

    results.sort(
        key=lambda item: item["predicted_sales"],
        reverse=True,
    )

    return {
        "count": len(results),
        "families": results,
    }


# ==================================================
# HISTORICAL SQL ANALYTICS
# ==================================================

# --------------------------------------------------
# Historical overview
# --------------------------------------------------

@app.get("/api/v1/analytics/historical/overview")
def get_historical_overview():
    result = query_database(
        """
        SELECT
            COUNT(*) AS observed_days,
            MIN(date) AS start_date,
            MAX(date) AS end_date,
            SUM(total_sales) AS total_sales,
            AVG(total_sales) AS average_daily_sales
        FROM daily_sales
        """
    )[0]

    dimensions = query_database(
        """
        SELECT
            (SELECT COUNT(*) FROM stores) AS store_count,
            (
                SELECT COUNT(DISTINCT family)
                FROM family_daily_sales
            ) AS family_count
        """
    )[0]

    return {
        "total_historical_sales": round(
            result["total_sales"], 2
        ),
        "average_daily_sales": round(
            result["average_daily_sales"], 2
        ),
        "observed_days": result["observed_days"],
        "start_date": result["start_date"],
        "end_date": result["end_date"],
        "store_count": dimensions["store_count"],
        "product_family_count": dimensions["family_count"],
        "measure": "units",
    }


# --------------------------------------------------
# Historical sales trends
# --------------------------------------------------

@app.get("/api/v1/analytics/historical/trends")
def get_historical_trends(
    granularity: Literal["daily", "monthly"] = "monthly",
):
    if granularity == "daily":
        results = query_database(
            """
            SELECT
                date AS period,
                ROUND(total_sales, 2) AS total_sales
            FROM daily_sales
            ORDER BY date
            """
        )

    else:
        results = query_database(
            """
            SELECT
                printf('%04d-%02d', year, month) AS period,
                ROUND(SUM(total_sales), 2) AS total_sales
            FROM monthly_store_family_sales
            GROUP BY year, month
            ORDER BY year, month
            """
        )

    return {
        "granularity": granularity,
        "count": len(results),
        "trends": results,
    }


# --------------------------------------------------
# Historical store rankings
# --------------------------------------------------

@app.get("/api/v1/analytics/historical/stores")
def get_historical_stores(
    limit: int = Query(default=10, ge=1, le=54),
):
    results = query_database(
        """
        SELECT
            s.store_nbr,
            s.city,
            s.state,
            s.type,
            s.cluster,
            ROUND(SUM(d.total_sales), 2) AS total_sales
        FROM store_daily_sales AS d
        JOIN stores AS s
            ON d.store_nbr = s.store_nbr
        GROUP BY
            s.store_nbr,
            s.city,
            s.state,
            s.type,
            s.cluster
        ORDER BY total_sales DESC
        LIMIT ?
        """,
        (limit,),
    )

    return {
        "count": len(results),
        "stores": results,
    }


# --------------------------------------------------
# Historical product-family rankings
# --------------------------------------------------

@app.get("/api/v1/analytics/historical/families")
def get_historical_families(
    limit: int = Query(default=10, ge=1, le=33),
):
    results = query_database(
        """
        SELECT
            family,
            ROUND(SUM(total_sales), 2) AS total_sales,
            SUM(promotion_items) AS promotion_items
        FROM family_daily_sales
        GROUP BY family
        ORDER BY total_sales DESC
        LIMIT ?
        """,
        (limit,),
    )

    return {
        "count": len(results),
        "families": results,
    }
