# RetailIQ — Model Evaluation Report

## 1. Model Overview

RetailIQ uses a global LightGBM regression model to forecast daily sales across 54 stores and 33 product families.

- **Model:** LightGBM
- **Forecast horizon:** 16 days
- **Forecasting approach:** Recursive multi-step forecasting
- **Training observations:** Up to approximately 3 million historical records
- **Store-family series:** 1,782
- **Input features:** 40
- **Target:** Daily sales

## 2. Feature Engineering

The model uses the following feature groups:

- Calendar: weekday, day, month, quarter, year and weekend indicators.
- Historical sales: 1, 7, 14, 21 and 28-day lags.
- Rolling statistics: 7, 14 and 28-day means, rolling standard deviations and observation counts.
- Store characteristics: store number, city, state, type and cluster.
- Promotions: current promotion counts and historical promotion indicators.
- Holidays: national, regional and local holiday indicators, events and other holiday categories.

Missing historical sales observations are preserved rather than artificially filled.

During recursive forecasting, predicted sales replace actual future sales when calculating subsequent lag and rolling features. This prevents future-sales leakage.

## 3. Baseline Model

The strongest baseline was the previous-week seasonal-naïve method.

It repeats the most recent seven actual daily sales values in weekly order to generate a 16-day forecast.

### Validation baseline performance

| Metric | Result |
|---|---:|
| MAE | 74.456 |
| RMSE | 294.502 |
| WAPE | 15.70% |

## 4. Chronological Validation

Three non-overlapping 16-day validation windows were evaluated.

| Fold | Forecast period | LightGBM MAE |
|---|---|---:|
| 1 | 13–28 June 2017 | 61.789 |
| 2 | 29 June–14 July 2017 | 62.270 |
| 3 | 15–30 July 2017 | 64.556 |

### Pooled validation performance

| Metric | Previous-week baseline | LightGBM |
|---|---:|---:|
| MAE | 74.456 | 62.872 |
| RMSE | 294.502 | 253.548 |
| WAPE | 15.70% | 13.26% |

LightGBM reduced pooled MAE by approximately **15.56%** and RMSE by approximately **13.91%**.

## 5. Independent Holdout Evaluation

The final independent holdout period was 31 July–15 August 2017.

The model was trained using historical data available through 30 July 2017. Actual sales from the holdout period were not used for training or recursive feature updates.

### Holdout performance

| Metric | Previous-week baseline | LightGBM |
|---|---:|---:|
| MAE | 96.535 | 79.471 |
| RMSE | 348.382 | 267.923 |
| WAPE | 20.665% | 17.012% |

### Improvement over baseline

- MAE improvement: **17.68%**
- RMSE improvement: **23.10%**
- WAPE improvement: **3.65 percentage points**

The independent holdout confirms that LightGBM outperforms the seasonal-naïve baseline across all three evaluation metrics.

## 6. Model Configuration

The initial LightGBM configuration:

- Objective: regression with L1 loss
- Estimators: 300
- Learning rate: 0.05
- Number of leaves: 31
- Maximum bins: 127
- Minimum child samples: 100
- Row subsampling: 0.8
- Feature subsampling: 0.8
- L2 regularisation: 1.0
- Random seed: 42

The same configuration was used across validation folds and the independent holdout.

## 7. Computational Efficiency

On a local Apple Silicon MacBook Air:

- Three-fold validation training and evaluation: approximately 40 seconds.
- Independent holdout training and evaluation: approximately 14 seconds.

These results demonstrate that the global forecasting approach can process the dataset efficiently on local hardware.

## 8. Limitations and Considerations

- Forecast accuracy varies across dates, stores and product families.
- Holdout WAPE is higher than validation WAPE, indicating that the holdout period was more challenging.
- Promotion and holiday relationships are predictive associations, not evidence of causal effects.
- Future promotion information is assumed to be available when forecasting.
- The model has not yet been evaluated on genuinely unseen dates after the dataset's final training date.
- Further feature-importance and error analysis may help explain model behaviour.

## 9. Current Conclusion

The initial global LightGBM model outperforms the previous-week seasonal-naïve baseline on both chronological validation and independent holdout evaluation.

It provides a strong foundation for the final forecasting pipeline and deployment.

**Current status:** Initial model evaluation completed. Final model training, production inference and deployment remain pending.