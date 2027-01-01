# RetailIQ — Retail Sales Intelligence & Forecasting

RetailIQ is an end-to-end retail analytics and machine-learning forecasting platform. It combines historical sales intelligence, multi-step sales forecasting, a REST API, and an interactive analytics dashboard.

The project is built around the Corporación Favorita Grocery Sales Forecasting dataset.

## Application Preview

![RetailIQ Executive Dashboard](frontend/public/dashboard-preview.png)

*Executive dashboard showcasing historical retail sales analytics and forecasting insights.*

## Project Overview

RetailIQ provides two complementary capabilities:

- **Historical analytics:** Explore sales trends, store performance, product-family performance, and historical demand patterns.
- **Machine-learning forecasting:** Generate recursive, multi-step daily sales predictions across stores and product families using LightGBM.

The platform includes a React dashboard, a FastAPI backend, a SQLite analytics database, and a separate machine-learning pipeline.

## Key Results

| Metric | Result |
|---|---:|
| Historical records | 3,008,016 |
| Historical coverage | Jan 2013 – Aug 2017 |
| Stores | 54 |
| Product families | 33 |
| Forecast series | 1,782 |
| Forecast horizon | 16 days |
| Forecast records | 28,512 |
| Model | LightGBM |
| Model features | 40 |

### Model Evaluation

The model uses time-based validation and recursive multi-step forecasting.

| Metric | Validation | Independent holdout |
|---|---:|---:|
| MAE | 62.872 | 79.471 |
| RMSE | 253.548 | 267.923 |
| WAPE | 13.26% | 17.012% |

The previous-week baseline achieved a WAPE of 15.70% in its reported evaluation. The LightGBM model improves on the baseline in pooled validation, but its independent holdout WAPE is higher than that baseline figure.

These results are reported separately to avoid presenting validation performance as independent test performance.

## Features

### Executive Dashboard

- Historical sales overview
- Average daily sales
- Store and product-family performance rankings
- Historical sales trends
- Forecast summary
- Model performance indicators

### Sales Forecast

- Store-level and product-family filtering
- Configurable forecast horizon
- Daily predicted sales
- Forecast visualization and tabular results
- Model evaluation metrics

### Store Insights

- Store-level historical sales rankings
- Forecast sales comparisons
- Store performance summaries

### Model Insights

- Model architecture and methodology
- Evaluation metrics
- Dataset and forecast coverage
- Forecasting methodology and limitations

## Technology Stack

**Frontend**
- React 19
- TypeScript
- Vite
- React Router
- Lucide React

**Backend**
- Python
- FastAPI
- SQLite
- Uvicorn

**Machine Learning**
- LightGBM
- Pandas
- NumPy
- Scikit-learn
- Joblib

## System Architecture

```text
Historical Retail Dataset
         |
         v
Data Preparation & Feature Engineering
         |
         v
Time-Based Model Training
         |
         v
LightGBM Forecasting Model
         |
         v
Recursive 16-Day Forecast Generation
         |
         v
Forecast CSV ------------------+
                               |
Historical Analytics           |
         |                     |
         v                     v
SQLite Analytics Database   FastAPI Backend
                               |
                               v
                         React Frontend
                               |
                               v
                      RetailIQ Dashboard
```

## Forecasting Methodology

RetailIQ uses a LightGBM gradient-boosting regression model to predict daily sales across store and product-family combinations.

The feature set contains 40 features, including:

- Historical sales lags
- Rolling sales statistics
- Promotion-related features
- Calendar and seasonal indicators
- Store and location information
- Holiday-related features

### Recursive Forecasting

The model generates predictions one day at a time.

After predicting a day, the predicted sales are added to the relevant series history. These predictions are then used to construct lag and rolling features for the next forecast day.

This process continues across the 16-day horizon.

Actual future sales are not used to update the recursive forecast during evaluation.

### Evaluation Strategy

The model is evaluated using chronological training and validation periods rather than random train-test splitting.

The independent holdout evaluates a 16-day forecast from the historical dataset. Performance is measured using:

- **MAE:** Mean Absolute Error
- **RMSE:** Root Mean Squared Error
- **WAPE:** Weighted Absolute Percentage Error

WAPE is calculated as:

```text
sum(abs(actual - prediction)) / sum(abs(actual)) * 100
```

## Dataset and Forecast Coverage

The historical dataset contains 3,008,016 records covering 54 stores and 33 product families, from January 2013 through August 2017.

The supplied forecast snapshot contains 28,512 records:

- 54 stores
- 33 product families
- 16 forecast days
- August 16–31, 2017

**Important:** The displayed forecast is a historical forecast snapshot associated with the dataset's original time period. It is not a live prediction for the current date.

## Project Structure

```text
RetailIQ/
├── backend/
│   ├── app/
│   │   └── main.py
│   ├── data/
│   │   ├── forecast.csv
│   │   └── retailiq_analytics.db
│   ├── tests/
│   └── build_analytics_db.py
│
├── frontend/
│   ├── public/
│   │   └── dashboard-preview.png
│   ├── src/
│   ├── package.json
│   └── vite.config.ts
│
├── ml/
│   ├── artifacts/
│   ├── reports/
│   ├── build_features.py
│   ├── train_model.py
│   ├── train_final_model.py
│   ├── generate_forecast.py
│   └── analyze_forecast_errors.py
│
├── .gitignore
└── README.md
```

## Getting Started

### Prerequisites

- Python
- Node.js and npm
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/Sohamk1484/RetailIQ.git
cd RetailIQ
```

### 2. Start the Backend

Create and activate a virtual environment:

```bash
python3 -m venv backend/.venv
source backend/.venv/bin/activate
```

Install the backend dependencies:

```bash
pip install fastapi uvicorn
```

Start the API from the project root:

```bash
uvicorn app.main:app --app-dir backend --reload
```

The backend will be available at:

`http://127.0.0.1:8000`

API documentation:

`http://127.0.0.1:8000/docs`

### 3. Start the Frontend

Open another terminal:

```bash
cd RetailIQ/frontend
npm install
npm run dev
```

The Vite development server will display its local URL in the terminal.

If the backend is hosted separately, configure the frontend API base URL using the `VITE_API_BASE_URL` environment variable.

### 4. Machine-Learning Environment

The machine-learning pipeline uses a separate Python environment from the lightweight backend environment.

The ML environment requires the project's data-processing and modelling dependencies, including:

- NumPy
- Pandas
- PyArrow
- LightGBM
- Scikit-learn
- Joblib

The scripts under `ml/` cover dataset exploration, feature engineering, model training, forecast generation, baseline evaluation, and error analysis.

The processed datasets and trained model artifacts are not all included in the Git repository. Reproducing the complete ML pipeline requires obtaining the original dataset and generating the required intermediate artifacts.

## API Overview

The FastAPI backend exposes endpoints for health monitoring, metadata, forecasting, and historical analytics.

| Endpoint | Purpose |
|---|---|
| `GET /health` | Backend health and data availability |
| `GET /api/v1/metadata` | Dataset and forecast metadata |
| `GET /api/v1/forecast` | Retrieve sales forecasts |
| `GET /api/v1/analytics/overview` | Forecast analytics overview |
| `GET /api/v1/analytics/stores` | Store-level forecast analytics |
| `GET /api/v1/analytics/families` | Product-family forecast analytics |
| `GET /api/v1/analytics/historical/overview` | Historical sales overview |
| `GET /api/v1/analytics/historical/trends` | Historical daily or monthly trends |
| `GET /api/v1/analytics/historical/stores` | Historical store rankings |
| `GET /api/v1/analytics/historical/families` | Historical product-family rankings |

Interactive API documentation is available through FastAPI's `/docs` route.

## Model Limitations

- Forecast performance varies across stores and product families.
- Some stores show systematic overprediction during the independent holdout period.
- The independent holdout WAPE is higher than the reported previous-week baseline WAPE.
- The supplied forecast covers a historical period rather than current retail demand.
- The model should be re-evaluated on newer data before being used for operational business decisions.

## Future Improvements

- Improve store-level forecast calibration using validation-only evidence.
- Evaluate performance by store and product family.
- Expand temporal validation across additional forecast origins.
- Integrate updated retail data for genuinely forward-looking forecasts.
- Add monitoring for forecast drift and prediction errors.

## Author

**Soham Kulkarni**

GitHub: [Sohamk1484](https://github.com/Sohamk1484)

---

RetailIQ is an end-to-end portfolio project demonstrating retail data analytics, time-series feature engineering, machine-learning forecasting, API development, and full-stack application development.
