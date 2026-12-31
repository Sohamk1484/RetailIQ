
# RetailIQ — Forecasting Strategy

## 1. Forecasting Objective

Build a global machine-learning forecasting system that predicts daily unit sales for every store and product-family combination.

- Historical data: 2013-01-01 to 2017-08-15.
- Stores: 54.
- Product families: 33.
- Forecast horizon: up to 16 consecutive days.
- Target: `sales`.
- Forecast granularity: one prediction per date, store and product family.

The final system must support forecasting for individual store-family combinations and aggregated business analytics.

## 2. Forecasting Architecture

Use a global one-step-ahead forecasting model with recursive multi-day prediction.

The model learns from all store-family time series together.

For a 16-day forecast:

1. Predict sales for the first future day.
2. Add that prediction to the historical sequence.
3. Calculate the next day's lag and rolling features using available actual and previously predicted values.
4. Predict the next day.
5. Repeat until all 16 days are predicted.

This approach avoids using actual future sales when generating future predictions.

The forecasting implementation must distinguish between:
- Historical actual sales available at the forecast origin.
- Previously predicted sales generated during the recursive forecast.
- Future actual sales, which must never be used as prediction inputs.

## 3. Why a Global Model?

A global model can learn shared patterns across stores and product families.

Potential benefits:
- More training observations.
- Shared learning of weekly and seasonal patterns.
- Better use of information from smaller product-family series.
- Simpler deployment than maintaining 1,782 separate models.

Store and product-family identifiers must be represented appropriately as categorical features.

The model must retain store-specific and product-family-specific information rather than treating all series as interchangeable.

## 4. Feature Engineering Plan

### A. Calendar Features

Candidate features:
- Day of week.
- Day of month.
- Month.
- Quarter.
- Year.
- Weekend indicator.
- Day of year.
- Relevant holiday and event indicators.

Calendar features must be derived directly from the target prediction date.

### B. Historical Sales Features

Candidate lag features:
- Lag 1.
- Lag 7.
- Lag 14.
- Lag 21.
- Lag 28.

Candidate rolling features:
- Previous 7-day mean.
- Previous 14-day mean.
- Previous 28-day mean.
- Previous 7-day standard deviation.
- Previous 28-day standard deviation.

All rolling calculations must exclude the current target date.

During recursive forecasting, previously predicted sales may be used to update lag and rolling features.

### C. Calendar-Aware Historical Features

The historical training panel contains four missing calendar dates:

- 2013-12-25.
- 2014-12-25.
- 2015-12-25.
- 2016-12-25.

Lag and rolling features must represent actual calendar days, not simply previous available rows.

Implementation requirements:

1. Construct or use a complete daily calendar for each store-family series when generating historical features.
2. Preserve genuinely missing historical observations as missing values.
3. Do not automatically convert missing dates into zero sales.
4. Calculate lag features using exact calendar offsets.
5. Ensure rolling windows use only dates strictly before the prediction date.
6. Consider historical observation counts when calculating rolling statistics.
7. Verify lag alignment around December 25 and the following day.
8. Distinguish missing historical observations from genuine zero-sales observations.
9. Use the same calendar-alignment rules during training, validation and recursive inference.

A lag of 7 must represent sales exactly seven calendar days earlier, even when an intermediate date is absent.

### D. Store and Product Features

Candidate features:
- Store number.
- Store city.
- Store state.
- Store type.
- Store cluster.
- Product family.

Categorical encoding must be consistent between training, validation and inference.

### E. Promotion Features

Candidate features:
- Promotion indicator for the forecast date.
- Historical promotion patterns where useful.

Future promotion values may only be used when they are genuinely available at the forecast origin.

The known promotion information in the competition test dataset may be used for its corresponding forecast dates.

### F. External Features

Potential candidates:
- Correctly mapped holidays and events.
- Oil prices, if their availability and chronological validation justify their use.
- Transactions only if available at the forecast origin.

Do not use future transaction counts as model inputs.

Oil price handling must preserve the distinction between missing prices and unavailable dates. Any filling or interpolation strategy must avoid using future information.

Holiday mapping must respect the geographic scope:
- National holidays apply to all stores.
- Regional holidays apply to stores in the matching state.
- Local holidays apply to stores in the matching city.

Transferred holiday records must be handled according to the validated EDA findings.

## 5. Baseline Models

Before evaluating advanced models, implement and measure:

1. Previous-day naïve forecast.
2. Previous-week seasonal naïve forecast.
3. Historical rolling-average baseline.

These baselines will establish whether machine learning provides meaningful improvement.

All baselines must follow the same recursive forecasting rules and information availability as the machine-learning models.

## 6. Machine-Learning Models

Evaluate suitable global regression models.

Candidates:
- LightGBM.
- Scikit-learn HistGradientBoostingRegressor.
- Extra Trees Regressor, if computationally practical.

Compare models using identical chronological validation periods and feature availability.

Select the final model based on:
- Validation performance.
- Stability across forecast horizons.
- Performance across stores and product families.
- Computational cost.
- Memory requirements.
- Deployment practicality.

Model complexity must be justified by measurable improvements over the baselines.

## 7. Validation Strategy

Random train-test splitting is prohibited.

Use chronological rolling-origin validation.

Each validation window must:

- Train only on observations available before its forecast origin.
- Predict the next 16 consecutive calendar days.
- Simulate recursive forecasting.
- Never use actual sales from inside the forecast window as input features.
- Evaluate predictions against actual sales after forecasting.
- Use only external information that would genuinely have been available at the forecast origin.

The validation process must reproduce the intended production forecasting workflow.

Evaluate performance:
- Across all 16 forecast horizons.
- Across stores.
- Across product families.
- Across high-volume and low-volume series.

Keep a final untouched chronological holdout for the final model assessment.

Feature engineering and preprocessing must not introduce information from validation or holdout periods into model training.

## 8. Evaluation Metrics

Primary metrics:
- MAE.
- RMSE.

Additional metrics:
- RMSLE, if appropriate.
- WAPE for aggregate business-level accuracy.

Avoid relying exclusively on percentage error metrics because many observations have zero sales.

Report:
- Overall performance.
- Performance by forecast horizon.
- Performance by store.
- Performance by product family.
- Aggregate business-level performance.

Compare all models against the same baseline results.

## 9. Leakage Prevention

Strictly prohibit:

- Random splitting of time-series observations.
- Future sales in lag or rolling features.
- Rolling statistics that include the target date.
- Actual validation-period sales during recursive prediction.
- Future transactions unavailable at prediction time.
- Backfilling future external information into historical features.
- Fitting preprocessing or encoders using validation or holdout data.
- Using information from the final holdout during model selection.
- Using future promotion or holiday information unless it is genuinely known at the forecast origin.

Every feature must be available at the time its prediction is made.

## 10. Data and Computational Efficiency

- Preserve the raw dataset.
- Use appropriate data types.
- Preserve `float64` precision for the sales target and important aggregations.
- Avoid unnecessary copies of the 3-million-row training dataset.
- Reuse prepared datasets and features where possible.
- Save intermediate processed data in an efficient format when useful.
- Prefer efficient columnar formats such as Parquet for large intermediate datasets.
- Keep training separate from API inference.
- Do not load the raw training dataset in the deployed API.
- Keep the final inference artifact and its dependencies practical for Vercel deployment.

Training and validation scripts must be reproducible.

## 11. Final Deliverables

Expected outputs:

- Reproducible feature-engineering pipeline.
- Baseline evaluation results.
- Model comparison report.
- Chronological validation report.
- Final trained model artifact.
- Feature-importance analysis.
- Model evaluation visualizations.
- Documented limitations and forecasting assumptions.

## 12. Important Decision Rule

Do not begin model training until:

1. The forecasting design is reviewed.
2. Feature definitions are finalized.
3. Calendar-aware lag and rolling logic is designed and tested.
4. Leakage prevention is verified.
5. Chronological validation logic is implemented and tested.
6. Baseline forecasting logic is defined.

Only proceed to model training after these requirements are satisfied.
