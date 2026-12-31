
# RetailIQ — Forecast Error Analysis

## 1. Objective

This analysis evaluates the LightGBM forecasting model across the independent 16-day holdout period from July 31 to August 15, 2017.

The objectives are to:

- Examine whether forecast errors increase with forecast horizon.
- Identify product families with higher absolute and relative prediction errors.
- Understand where forecasting performance is stronger or weaker.
- Preserve the independent holdout as an evaluation dataset rather than using it for model tuning.

## 2. Evaluation Setup

| Item | Details |
|---|---|
| Model | LightGBM L1 Regression |
| Forecast strategy | Recursive multi-step forecasting |
| Training cutoff | July 30, 2017 |
| Holdout period | July 31 – August 15, 2017 |
| Forecast horizon | 16 days |
| Product families | 33 |
| Stores | 54 |
| Records evaluated | 28,512 |
| Records per forecast day | 1,782 |

The model was trained using historical observations available through July 30, 2017.

Predictions were generated recursively. Previously predicted values were used to update historical sales features for subsequent forecast days. Actual future sales were not used to construct recursive prediction features.

## 3. Overall Holdout Performance

| Metric | Result |
|---|---:|
| MAE | 79.471 |
| RMSE | 267.923 |
| WAPE | 17.012% |

These results exactly match the previously completed independent holdout evaluation.

This confirms that the detailed prediction analysis reproduced the original evaluation results.

## 4. Forecast Horizon Analysis

| Forecast Day | MAE | RMSE | WAPE |
|---:|---:|---:|---:|
| 1 | 80.75 | 272.40 | 17.33% |
| 2 | 80.61 | 271.72 | 17.82% |
| 3 | 87.72 | 283.42 | 18.19% |
| 4 | 70.83 | 220.83 | 15.54% |
| 5 | 83.26 | 290.07 | 17.43% |
| 6 | 81.53 | 281.49 | 17.89% |
| 7 | 78.76 | 257.76 | 16.42% |
| 8 | 75.52 | 227.22 | 16.45% |
| 9 | 81.15 | 273.91 | 17.03% |
| 10 | 75.42 | 267.15 | 16.60% |
| 11 | 81.86 | 273.50 | 17.26% |
| 12 | 76.19 | 265.13 | 16.53% |
| 13 | 87.66 | 301.73 | 18.22% |
| 14 | 74.20 | 254.83 | 16.02% |
| 15 | 80.38 | 273.58 | 16.86% |
| 16 | 75.71 | 260.04 | 16.52% |

### Findings

- Lowest MAE occurred on forecast day 4: 70.83.
- Highest MAE occurred on forecast day 3: 87.72.
- Highest WAPE occurred on forecast day 13: 18.22%.
- WAPE remained between approximately 15.54% and 18.22%.

There is no clear monotonic increase in prediction error as the forecast horizon increases.

The model therefore demonstrates reasonably consistent performance throughout this particular 16-day holdout period.

This does not establish that performance will remain equally stable across other seasons or longer forecasting horizons.

## 5. Product Family Error Analysis

The following table ranks product families by absolute MAE, from highest to lowest.

| Product Family | MAE | RMSE | WAPE |
|---|---:|---:|---:|
| Celebration | 143.80 | 394.41 | 17.11% |
| School and Office Supplies | 143.06 | 421.44 | 20.00% |
| Beauty | 128.31 | 400.57 | 18.63% |
| Players and Electronics | 118.50 | 338.83 | 17.37% |
| Automotive | 118.16 | 349.87 | 15.38% |
| Books | 118.04 | 339.73 | 16.00% |
| Prepared Foods | 116.10 | 342.84 | 15.92% |
| Eggs | 113.78 | 327.79 | 19.58% |
| Ladieswear | 103.83 | 342.10 | 21.96% |
| Dairy | 100.44 | 274.33 | 17.35% |
| Grocery I | 98.92 | 289.19 | 17.23% |
| Hardware | 96.68 | 271.49 | 17.59% |
| Magazines | 88.73 | 250.06 | 17.87% |
| Liquor, Wine, Beer | 87.35 | 334.11 | 18.48% |
| Home and Kitchen II | 83.93 | 267.35 | 16.43% |
| Home Care | 82.61 | 282.65 | 17.15% |
| Lingerie | 81.86 | 275.06 | 15.80% |
| Personal Care | 78.30 | 235.96 | 14.79% |
| Lawn and Garden | 74.07 | 254.89 | 15.71% |
| Meats | 71.00 | 239.49 | 16.30% |
| Frozen Foods | 67.74 | 281.59 | 18.77% |
| Grocery II | 62.97 | 219.96 | 15.79% |
| Deli | 60.52 | 242.48 | 15.95% |
| Home Appliances | 58.97 | 195.61 | 14.32% |
| Home and Kitchen I | 53.06 | 186.24 | 14.81% |
| Produce | 47.48 | 185.90 | 17.76% |
| Baby Care | 43.04 | 143.46 | 15.09% |
| Seafood | 39.01 | 121.73 | 17.06% |
| Pet Supplies | 36.43 | 122.16 | 14.31% |
| Beverages | 34.74 | 109.04 | 15.39% |
| Poultry | 29.28 | 87.92 | 14.20% |
| Bread/Bakery | 21.62 | 47.62 | 20.09% |
| Cleaning | 20.20 | 50.72 | 21.07% |

Each product family contains 864 evaluation records.

### Highest absolute errors

The largest MAE values occur in:

1. Celebration
2. School and Office Supplies
3. Beauty
4. Players and Electronics
5. Automotive

These families contribute relatively large absolute prediction errors.

### Highest relative errors

The largest WAPE values occur in:

1. Ladieswear — 21.96%
2. Cleaning — 21.07%
3. Bread/Bakery — 20.09%
4. School and Office Supplies — 20.00%
5. Eggs — 19.58%

Absolute MAE and WAPE measure different aspects of performance.

A family can have a relatively low MAE but a high WAPE because its total sales volume is smaller.

Therefore, both metrics should be considered when evaluating performance across product families.

## 6. Interpretation

The analysis highlights three observations:

1. Forecast errors do not consistently increase across the 16-day horizon.
2. Product families differ considerably in absolute prediction error.
3. Relative forecasting difficulty does not necessarily correspond to absolute error magnitude.

The results suggest that a single global model can provide useful forecasts across all 33 product families, but prediction accuracy is not uniform.

The observed differences may be related to sales volume, demand variability, intermittent sales, promotional activity, or other family-specific patterns. These explanations have not been independently established by this analysis.

## 7. Methodological Limitations

- The analysis covers one independent 16-day holdout period.
- Product-family metrics aggregate predictions across all 54 stores.
- The holdout results are descriptive and should not be treated as evidence of performance across every season.
- MAE is sensitive to the scale of sales.
- WAPE can be difficult to interpret for groups with very low total actual sales.
- Error metrics do not establish the causes of prediction errors.
- This analysis does not use the holdout results to select features, adjust hyperparameters, or redesign the model.

## 8. Generated Reports

The following files contain the underlying evaluation results:

| File | Purpose |
|---|---|
| `holdout_predictions.csv` | Individual actual and predicted values |
| `forecast_horizon_errors.csv` | Error metrics for each forecast day |
| `product_family_errors.csv` | Error metrics by product family |
| `product_family_horizon_errors.csv` | Error metrics by product family and forecast day |

All files are stored in `ml/reports/`.

## 9. Conclusion

The LightGBM model achieved an overall holdout WAPE of 17.012%, with no consistent deterioration in accuracy across the 16-day forecasting horizon.

The analysis also identified product families with comparatively high absolute and relative prediction errors.

These findings provide a more detailed understanding of model behaviour and establish a foundation for future improvements.

The independent holdout remains an evaluation benchmark and has not been used for model tuning.
