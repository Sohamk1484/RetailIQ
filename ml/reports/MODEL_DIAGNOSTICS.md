
# RetailIQ — Model Diagnostics Report

## 1. Objective

This report documents the initial LightGBM forecasting model's performance, feature importance and diagnostic findings.

The objective is to assess whether the model improves on a seasonal-naïve baseline and understand which feature groups contribute most to its predictions.

## 2. Model Configuration

**Model:** LightGBM Regressor

**Objective:** L1 regression

**Configuration:**

- Estimators: 300
- Learning rate: 0.05
- Number of leaves: 31
- Maximum bins: 127
- Minimum child samples: 100
- Feature fraction: 0.8
- Row subsampling: 0.8
- L2 regularization: 1.0
- Random state: 42

**Forecasting approach:** Recursive 16-day forecasting using a global model across 54 stores and 33 product families.

## 3. Chronological Validation Results

Three non-overlapping 16-day validation windows were evaluated.

| Fold | Forecast period | MAE | RMSE | WAPE |
|---|---|---:|---:|---:|
| 1 | Jun 13–28, 2017 | 61.789 | 240.072 | 13.54% |
| 2 | Jun 29–Jul 14, 2017 | 62.270 | 274.685 | 12.84% |
| 3 | Jul 15–30, 2017 | 64.556 | 244.485 | 13.40% |
| **Pooled** | **Jun 13–Jul 30, 2017** | **62.872** | **253.548** | **13.26%** |

### Seasonal-naïve baseline comparison

| Metric | Previous-week baseline | LightGBM |
|---|---:|---:|
| MAE | 74.456 | 62.872 |
| RMSE | 294.502 | 253.548 |
| WAPE | 15.70% | 13.26% |

Improvement:

- MAE: 15.56%
- RMSE: 13.91%
- WAPE: 2.44 percentage points

LightGBM outperformed the seasonal-naïve baseline in all three validation folds.

## 4. Independent Holdout Evaluation

The final independent holdout was evaluated using July 31–August 15, 2017.

Training cutoff: July 30, 2017.

Evaluation records: 28,512.

| Metric | Previous-week baseline | LightGBM |
|---|---:|---:|
| MAE | 96.535 | 79.471 |
| RMSE | 348.382 | 267.923 |
| WAPE | 20.665% | 17.012% |

### Holdout improvement

- MAE improvement: 17.68%
- RMSE improvement: 23.10%
- WAPE improvement: 3.65 percentage points

The model outperformed the seasonal-naïve baseline on all three metrics.

This independent evaluation provides evidence that the improvement generalizes beyond the model-selection validation windows.

## 5. Feature Importance

Gain-based feature importance was calculated from a diagnostic model trained on all available historical observations.

### Top 10 individual features

| Rank | Feature | Gain contribution |
|---:|---|---:|
| 1 | sales_rolling_mean_7 | 46.770% |
| 2 | sales_rolling_std_28 | 24.425% |
| 3 | sales_rolling_mean_28 | 10.009% |
| 4 | sales_rolling_mean_14 | 7.775% |
| 5 | sales_rolling_std_7 | 3.912% |
| 6 | sales_lag_7 | 2.552% |
| 7 | sales_lag_14 | 0.765% |
| 8 | family | 0.661% |
| 9 | sales_lag_1 | 0.610% |
| 10 | day_of_year | 0.489% |

### Feature group contribution

| Feature group | Gain contribution |
|---|---:|
| Historical sales | 97.66% |
| Calendar | 1.33% |
| Series identity and store | 0.84% |
| Promotions | 0.12% |
| Holidays and events | 0.05% |

### Interpretation

Historical sales features dominate the model's decisions.

The seven-day rolling mean is the strongest individual feature, suggesting that recent demand levels provide substantial predictive information.

The 28-day rolling standard deviation is also highly influential, indicating that historical demand variability helps the model distinguish different sales patterns.

Calendar features provide additional information. Store and product-family identity contribute to differences across retail series.

Promotion and holiday features have comparatively low aggregate gain importance. This does not establish that these features are unhelpful. Their effects may be concentrated in particular dates, stores or product families.

Feature importance is not a causal explanation and does not independently measure the performance contribution of a feature.

## 6. Forecasting and Leakage Controls

The evaluation uses recursive forecasting.

For each forecast origin:

1. The model is trained using observations available on or before the origin.
2. Historical sales features are initialized using available historical observations.
3. The first future day is predicted.
4. Its prediction is added to the sales history.
5. Subsequent lag and rolling features use previous predictions rather than actual future sales.
6. The process continues through the 16-day horizon.

The following controls were applied:

- Target sales excluded from model inputs.
- Record ID excluded from model inputs.
- Future actual sales not used to update recursive prediction history.
- Missing Christmas observations preserved in historical features.
- Known future calendar, holiday and promotion information retained.
- Chronological validation used instead of random splitting.
- Final holdout kept separate from model selection.

## 7. Performance Interpretation

The model demonstrates a meaningful improvement over the previous-week seasonal-naïve baseline.

The independent holdout results are particularly encouraging because the model achieved lower MAE, RMSE and WAPE.

The holdout errors are higher than the pooled validation errors. This indicates that performance varies across forecast periods and should not be represented using validation results alone.

The current results establish a strong initial forecasting model, but do not establish optimal performance across every store, product family or forecast horizon.

## 8. Limitations and Further Work

Potential improvements and additional investigations:

1. Evaluate errors by forecast horizon.
2. Examine performance by product family and store.
3. Investigate promotion and holiday effects at subgroup level.
4. Assess whether alternative objectives or model configurations improve independent performance.
5. Compare model performance with additional suitable forecasting approaches if they offer meaningful value.
6. Train and save the final production model using all available historical training observations after model selection is complete.
7. Validate the production inference pipeline against the Kaggle test data.

Feature importance should be supplemented with controlled ablation experiments before removing or retaining features based on their predictive contribution.

## 9. Generated Reports

| File | Description |
|---|---|
| `baseline_metrics.csv` | Seasonal-naïve validation results |
| `lightgbm_metrics.csv` | LightGBM chronological validation results |
| `holdout_metrics.csv` | Independent holdout comparison |
| `feature_importance.csv` | Individual feature importance |
| `feature_group_importance.csv` | Aggregated feature-group importance |

## 10. Conclusion

The initial RetailIQ LightGBM model successfully outperformed the previous-week seasonal-naïve baseline across three chronological validation folds and the independent 16-day holdout.

The independent holdout showed:

- MAE: 79.471
- RMSE: 267.923
- WAPE: 17.012%

These results provide a strong foundation for the next development stage: model refinement, subgroup diagnostics and final production model preparation.
