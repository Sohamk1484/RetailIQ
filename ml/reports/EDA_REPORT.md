# RetailIQ — Exploratory Data Analysis (EDA) Report

**Scope:** Comprehensive empirical analysis of the RetailIQ store-sales dataset (`ml/data/raw/`), synthesized directly from existing EDA scripts (`ml/*.py`), generated report tables (`ml/reports/*.csv`), charts (`ml/reports/*.png`), and read-only verification checks against the raw CSV files.
**Constraints respected:** Existing analysis scripts and raw datasets were not modified. No feature engineering or model training has been performed.

---

## Executive Summary

- **Panel scale & integrity:** `train.csv` contains **3,000,888 rows** spanning **1,684 observed dates** (`2013-01-01` to `2017-08-15`) across **54 stores** and **33 product families**, forming a complete dense panel (`1,684 × 54 × 33 = 3,000,888`) with zero missing values, zero duplicate keys, and zero negative sales. The only missing calendar dates are **December 25** in 2013, 2014, 2015, and 2016 (4 days total).
- **Target skewness & zero inflation:** Total recorded sales equal **1,073,644,952.20** under raw `float64` (and exact `Decimal`) summation of `ml/data/raw/train.csv`, compared with **1,073,644,928.00** from direct `float32` summation in `explore_dataset.py` (a `−24.20` IEEE-754 `float32` rounding difference) and **1,073,644,952.28** summed from `float32`-derived `daily_sales.csv`. Sales are heavily right-skewed (mean **357.78**, median **11.00**, std **1,102.00**, max **124,717.00**, skewness **7.36**), and **939,130 records (31.30%)** are exactly zero. Zero sales decline steadily from **50.45% (2013)** to **15.09% (2017)**, coinciding with stores and product families having later first observed positive-sales dates and annual New Year's Day closures—not solely noise or missing data.
- **High concentration:** The **top 5 families** (`GROCERY I`, `BEVERAGES`, `PRODUCE`, `CLEANING`, `DAIRY`) generate **78.72%** of total sales, and the **top 10 families** generate **93.04%**. Store type `A` (9 stores) and type `D` (18 stores) together represent **65.58%** of total sales.
- **Strong seasonality & upward trend:** Weekends dominate (`Sunday`: **825,218.10**, `Saturday`: **772,205.60** avg daily sales) vs. a Thursday trough (**505,269.20**). December peaks at **808,565.30** avg daily sales vs. February's low of **571,895.25**. Yearly *mean* daily sales grew from **385,766.52 (2013)** to **855,581.80 (2017 partial)**, making naive yearly-total comparisons misleading.
- **Promotions expanded over time:** Promoted rows (`onpromotion > 0`) average **1,137.69** sales vs. **158.25** without promotions—a strong *association*, not a proven causal lift, because promotion adoption rose from **0.00% (2013)** to **45.26% (2017)** alongside overall sales growth and heavier promotion of high-volume staples.
- **Transactions correlate strongly but pose leakage risk:** Store-level `transactions` match **91.81%** of store-date sales pairs (`r = 0.8374` globally; store-level mean `r = 0.5793`, ranging from `0.0587` at Store 23 to `0.9024` at Store 53). Because `transactions.csv` ends on **`2017-08-15`**, contemporaneous transactions are unavailable for the forecast horizon (`2017-08-16` to `2017-08-31`).
- **Oil correlation is confounded by trend:** WTI oil price shows a strong overall negative correlation with sales (daily Pearson **`r = -0.7050`**, monthly **`r = -0.7796`**), yet within-year daily correlations vary wildly from **`-0.6804` (2014)** to **`+0.1551` (2016)** and **`+0.0794` (2017)**—indicating secular trend confounding rather than a stable inverse causal effect.
- **Major anomalies discovered:** Notable discontinuities include abrupt multi-month drops in **`PRODUCE` and `BEVERAGES`** during 2014–2015, elevated sales coinciding with the **2016-04-16 Manabí earthquake** (plus 31 `Terremoto Manabi` event rows), single-day bulk spikes (up to **124,717.00** for Store 2 `GROCERY I`), and **`BOOKS`**, which had **zero sales until `2016-10-08`**, **96.96% zero rows**, and **0% promotions**.

---

## 1. Dataset Overview and Structure

The dataset consists of seven CSV files located in `ml/data/raw/`, originally inspected via `ml/inspect_dataset.py` and `ml/analyze_supporting_data.py`.

| File | Size (MB) | Rows | Columns | Column Names | Date Range | Unique Dates | Missing Values | Duplicate Rows |
|---|---:|---:|---:|---|---|---:|---|---:|
| `train.csv` | 116.16 | 3,000,888 | 6 | `id`, `date`, `store_nbr`, `family`, `sales`, `onpromotion` | `2013-01-01` to `2017-08-15` | 1,684 | None | 0 |
| `test.csv` | 0.97 | 28,512 | 5 | `id`, `date`, `store_nbr`, `family`, `onpromotion` | `2017-08-16` to `2017-08-31` | 16 | None | 0 |
| `stores.csv` | < 0.01 | 54 | 5 | `store_nbr`, `city`, `state`, `type`, `cluster` | N/A | N/A | None | 0 |
| `oil.csv` | 0.02 | 1,218 | 2 | `date`, `dcoilwtico` | `2013-01-01` to `2017-08-31` | 1,218 | `dcoilwtico`: 43 (3.53%) | 0 |
| `holidays_events.csv` | 0.02 | 350 | 6 | `date`, `type`, `locale`, `locale_name`, `description`, `transferred` | `2012-03-02` to `2017-12-26` | 312 | None | 0 |
| `transactions.csv` | 1.48 | 83,488 | 3 | `date`, `store_nbr`, `transactions` | `2013-01-01` to `2017-08-15` | 1,682 | None | 0 |
| `sample_submission.csv` | 0.33 | 28,512 | 2 | `id`, `sales` | N/A | N/A | None | 0 |

### Panel Structure & Forecast Horizon

- **Training panel:** `1,684 observed dates × 54 stores × 33 product families = 3,000,888 rows` (`id` `0` to `3,000,887`).
- **Test panel:** `16 dates × 54 stores × 33 product families = 28,512 rows` (`id` `3,000,888` to `3,029,399`).
- **Train/test separation:** Strict temporal split with **0 overlapping dates** between `train.csv` and `test.csv`.
- **Store metadata (`stores.csv`):** 54 stores distributed across **22 cities**, **16 states**, **5 store types** (`A`–`E`), and **17 clusters**.

### Supporting Analysis Scripts & Artifacts

| Script | Primary Purpose | Key Generated Outputs (`ml/reports/`) |
|---|---|---|
| `ml/inspect_dataset.py` | Raw schema, size, missingness, and date-range check | Console summary only |
| `ml/explore_dataset.py` | Core sales, store, family, promotion, and trend EDA | `daily_sales.csv`, `monthly_sales.csv`, `daily_sales_trend.png` |
| `ml/analyze_seasonality.py` | Weekday, calendar-month, and yearly sales aggregations | `weekday_sales_analysis.csv`, `monthly_seasonality_analysis.csv`, `yearly_sales_analysis.csv`, `weekday_sales.png`, `monthly_seasonality.png` |
| `ml/analyze_supporting_data.py` | Inspection of `stores`, `transactions`, `oil`, `holidays_events` | Console summary only |
| `ml/analyze_sales_relationships.py` | Transactions vs. sales and family-level promotion comparisons | `transaction_sales_relationship.csv`, `family_promotion_analysis.csv`, `promotion_sales_comparison.csv`, `transactions_vs_sales.png` |
| `ml/analyze_store_transactions.py` | Per-store transaction coverage and Pearson correlations | `store_transaction_validation.csv` |
| `ml/analyze_transaction_coverage.py` | Store recording windows and interior missing transaction dates | `transaction_date_coverage.csv` |
| `ml/analyze_holiday_impact.py` | Transferred-adjusted holiday/event/workday mapping & within-store checks | `holiday_category_summary.csv`, `holiday_type_sales_analysis.csv`, `holiday_weekday_comparison.csv`, `refined_holiday_sales_analysis.csv`, `holiday_sales_analysis.csv`, `store_holiday_calendar.csv`, `within_store_holiday_comparison.csv`, `within_store_weekday_holiday_comparison.csv` |
| `ml/analyze_oil_impact.py` | WTI oil missingness, coverage, daily and monthly correlations | `missing_oil_dates.csv`, `daily_sales_oil_analysis.csv`, `monthly_sales_oil_analysis.csv` |

---

## 2. Data Quality and Validation

### Structural & Key Validation

| Check | Result | Notes |
|---|---|---|
| Missing values in `train.csv`, `test.csv`, `stores.csv`, `holidays_events.csv`, `transactions.csv` | **0** | No null cells in these five files |
| Duplicate rows across all 7 raw files | **0** | No exact duplicate rows |
| Duplicate keys: `train (date, store_nbr, family)` & `id` | **0** | Clean unique primary keys |
| Duplicate keys: `transactions (date, store_nbr)` | **0** | Unique keys; matched records have 1-to-1 correspondence with store-date sales, though overall coverage is **91.81%** (not complete) |
| Duplicate dates: `oil.csv` | **0** | Validated by `validate="one_to_one"` in `analyze_oil_impact.py` |
| Duplicate dates: `holidays_events.csv` | **38** | Expected: multiple locales/events can fall on the same date (350 rows, 312 unique dates) |
| Negative sales values in `train.csv` | **0** | No negative return/adjustment entries recorded |
| Zero or negative values in `transactions.csv` | **0** | Observed range is `5` to `8,359` |
| Fractional sales values in `train.csv` | **462,113 (15.40%)** | Expected for weight-based items (e.g., produce, meats, deli) |
| Records with `sales == 0` and `onpromotion > 0` | **17** | Rare edge cases across 11 families (3 each in `HOME CARE` and `PERSONAL CARE`; 2 each in `HOME AND KITCHEN I` and `II`; 1 each in 7 other families) |
| Missing calendar dates in `train.csv` (`2013-01-01`–`2017-08-15`) | **4** | `2013-12-25`, `2014-12-25`, `2015-12-25`, `2016-12-25` (1,688 calendar days vs. 1,684 observed) |

### Cross-File Gaps & Precision Notes

1. **Missing oil values (`oil.csv`):**
   - `oil.csv` contains **1,218** rows (predominantly weekdays/trading days), of which **43 rows (3.53%)** have null `dcoilwtico` values (listed in `missing_oil_dates.csv`).
   - Within the **1,684** observed training dates, **1,163** have valid oil prices and **521** are missing (**481** dates absent from `oil.csv`—mainly weekends—plus **40** dates present in `oil.csv` with null price).
   - Within the 16-day test window (`2017-08-16` to `2017-08-31`), `oil.csv` contains **12** trading-day rows with **0** missing values (weekends absent).
2. **Missing transaction records (`transactions.csv`):**
   - Keys `(date, store_nbr)` are unique and join 1-to-1 on **matched** records, but overall transaction coverage is **91.81%**, not complete: **83,488 / 90,936** store-date pairs in `train.csv` match `transactions.csv` and **7,448 (8.19%)** are missing.
   - Crucially, **7,330** missing store-date pairs have `sales == 0` (e.g., closed days or dates prior to a store's first observed positive-sales date), while **118** missing pairs have **`sales > 0`**, representing true transaction-reporting gaps (e.g., Store 44 has 2 missing-transaction days with mean sales of **63,350.42** and max **74,026.95**; Store 45 has 2 days with mean **62,311.51** and max **74,597.10**).
   - `transactions.csv` has **1,682 unique dates** (2 fewer than `train.csv`'s 1,684) and **0 dates outside the training range**.
3. **Holiday metadata alignment (`holidays_events.csv`):**
   - **12** rows have `transferred == True` (moved to a corresponding `Transfer` date). Including them naively double-counts holidays.
   - **41** rows precede `train.csv`, **286** fall within `train.csv`, **1** falls inside `test.csv` (`2017-08-24`, Local `Holiday` in `Ambato`: *Fundacion de Ambato*), and **22** follow `test.csv` (`41 + 286 + 1 + 22 = 350`).
4. **Total-sales reconciliation & floating-point precision (`float64` vs. `float32`):**
   - Earlier EDA output (`explore_dataset.py`) loaded `sales` as `float32` and printed a direct total of **`1,073,644,928.00`**. Reconciling against both a fresh `float64` load and an exact arbitrary-precision `Decimal` sum parsed from the raw `ml/data/raw/train.csv` text confirms the discrepancy is purely IEEE-754 `float32` precision loss—at magnitude ~`1.0736 × 10⁹`, representable `float32` values are spaced by **`64.0`** (`1,073,644,928.00` vs. `1,073,644,992.00`), so the true sum rounds down to `1,073,644,928.00`.

| Source / Calculation Method | Total Sales | Difference vs. Exact `Decimal` | Precision Basis |
|---|---:|---:|---|
| Raw `train.csv` exact `Decimal` sum | **1,073,644,952.203068** | 0.000000 | Exact decimal text |
| Raw `train.csv` fresh `float64` sum | **1,073,644,952.203068** | 0.000000 | `float64` |
| `train.csv` loaded as `float32`, cast to `float64` then summed | 1,073,644,952.182481 | −0.020587 | `float32` input / `float64` accum. |
| `train.csv` direct `float32` `.sum()` (earlier EDA output) | **1,073,644,928.000000** | **−24.203068** | `float32` (ULP = 64.0) |
| `daily_sales.csv` summed in `float64` | 1,073,644,952.276100 | +0.073032 | `float32`-derived daily sums |
| `yearly_sales_analysis.csv` summed in `float64` | 1,073,644,960.000000 | +7.796932 | `float32`-derived yearly sums |
| `monthly_sales.csv` summed in `float64` | 1,073,644,967.000000 | +14.796932 | `float32`-derived monthly sums |

   - All raw totals in this report use **`1,073,644,952.20`** (`float64` / exact `Decimal`). Totals read from `daily_sales.csv`, `monthly_sales.csv`, and `yearly_sales_analysis.csv` are explicitly flagged as `float32`-derived aggregations.

---

## 3. Sales Distribution and Zero-Sales Observations

### Overall Target Distribution (`train.csv`, `n = 3,000,888`)

| Statistic | Value (`float64`) |
|---|---:|
| Total Sales (raw `float64` / exact `Decimal`) | 1,073,644,952.20 |
| Mean | 357.78 |
| Standard Deviation | 1,102.00 |
| Skewness | 7.36 |
| Min / 1st / 5th / 25th Percentile | 0.00 |
| Median (50th Percentile) | 11.00 |
| 75th Percentile | 195.85 |
| 90th Percentile | 867.00 |
| 95th Percentile | 1,965.00 |
| 99th Percentile | 5,507.00 |
| 99.9th Percentile | 12,076.23 |
| Maximum | 124,717.00 |
| Zero-sales records | 939,130 (31.30%) |
| Negative-sales records | 0 (0.00%) |

At the aggregated time-series level (from existing `float32`-derived reports):
- **Daily total sales (`daily_sales.csv`, `n = 1,684`):** min **2,511.62** (`2013-01-01`), max **1,463,084.00** (`2017-04-01`), sum **1,073,644,952.28**.
- **Monthly total sales (`monthly_sales.csv`, `n = 56`):** mean **19,172,231.55**, std **5,806,956.34**, min **9,658,959.00**, 25% **13,205,282.00**, median **20,463,868.00**, 75% **23,903,151.00**, max **29,640,288.00**, sum **1,073,644,967.00**.

### Drivers of Zero-Sales Observations

Zero-sales prevalence is not static noise—it drops sharply each year:

| Year | Total Records | Zero-Sales Records | Zero-Sales % |
|---|---:|---:|---:|
| 2013 | 648,648 | 327,273 | 50.45% |
| 2014 | 648,648 | 241,081 | 37.17% |
| 2015 | 648,648 | 189,816 | 29.26% |
| 2016 | 650,430 | 119,922 | 18.44% |
| 2017 (partial) | 404,514 | 61,038 | 15.09% |

Four distinct structural mechanisms generate these **939,130** zero-sales rows:

1. **Stores with late first observed positive-sales dates (8 stores after `2013-01-05`):**
   - Store `36` (`2013-05-09`, 34.70% zero), Store `53` (`2014-05-29`, 43.24%), Store `20` (`2015-02-13`, 54.47%), Store `29` (`2015-03-20`, 57.22%), Store `21` (`2015-07-24`, 61.30%), Store `42` (`2015-08-21`, 62.22%), Store `22` (`2015-10-09`, 68.55%), and Store `52` (`2017-04-20`, **93.54%** zero).
2. **Product families with late first observed positive-sales dates (12 families after `2013-01-05`):**
   - `PRODUCE` (`2013-03-16`), 7 families with first observed positive sales on `2014-01-01` (`HOME AND KITCHEN I`, `HOME AND KITCHEN II`, `HOME CARE`, `PLAYERS AND ELECTRONICS`, `CELEBRATION`, `PET SUPPLIES`, `MAGAZINES`), `LADIESWEAR` and `SCHOOL AND OFFICE SUPPLIES` (`2014-01-02`), `BABY CARE` (`2014-03-01`), and `BOOKS` (`2016-10-08`).
3. **New Year's Day closures:** On January 1 across all five years, **97.19%–99.05%** of rows are zero. Only **Store 25** recorded positive sales every Jan 1 (plus Store 36 on `2014-01-01`).
4. **Naturally intermittent / slow-moving categories:** High-sparsity families include `BOOKS` (**96.96%** zero), `BABY CARE` (**94.13%**), `SCHOOL AND OFFICE SUPPLIES` (**74.08%**), `HOME APPLIANCES` (**73.52%**), `LADIESWEAR` (**59.85%**), and `MAGAZINES` (**56.54%**). By contrast, core staples (`BREAD/BAKERY`, `BEVERAGES`, `CLEANING`, `DAIRY`, `MEATS`) sit at just **8.06%** zero (7,330–7,331 rows—almost identical to the 7,330 closed store-days missing transactions).

> **Why zero sales must NOT automatically be removed:**
> Removing zero-sales rows destroys critical domain signal and biases forecasts upward. First, **true zero demand** (slow-moving categories like `BOOKS` and `BABY CARE`, or New Year's Day store closures) represents real outcomes that a forecasting model must predict—especially under asymmetric/log-scale metrics like RMSLE, where predicting positive sales on a closed or zero-demand day creates severe error. Second, dropping zeros introduces **selection bias**, breaks the regular daily time-series grid required for lag and rolling-window operations, and hides store/family lifecycle transitions. Leading zeros (prior to a store's or family's first observed positive-sales date) should instead be *distinguished* analytically from operational zeros (e.g., closures or zero-demand days), rather than blindly filtered out across the dataset.

---

## 4. Store and Product-Family Analysis

### Store Composition & Performance (`stores.csv` + `train.csv`)

Stores span **22 cities**, **16 states**, and **17 clusters**. Quito (Pichincha) dominates with **18 stores** (Pichincha total: 19), followed by Guayaquil with **8 stores** (Guayas total: 11), and Santo Domingo and Cuenca with **3 stores** each.

| Store Type | Store Count | Total Sales | Avg Sales per Store | Share of Total Sales |
|---|---:|---:|---:|---:|
| A | 9 | 353,043,841.77 | 39,227,093.53 | 32.88% |
| B | 8 | 145,260,635.12 | 18,157,579.39 | 13.53% |
| C | 15 | 164,434,742.55 | 10,962,316.17 | 15.32% |
| D | 18 | 351,083,296.80 | 19,504,627.60 | 32.70% |
| E | 4 | 59,822,435.84 | 14,955,608.96 | 5.57% |

*(Type totals reflect exact `float64` group aggregations rounded to 2 decimal places.)*

**Top 10 Stores by Total Sales:**

| Store | City | State | Type | Cluster | Total Sales | Share % | Zero-Sales % |
|---:|---|---|---|---:|---:|---:|---:|
| 44 | Quito | Pichincha | A | 5 | 62,087,553.25 | 5.78% | 17.95% |
| 45 | Quito | Pichincha | A | 11 | 54,498,010.42 | 5.08% | 19.36% |
| 47 | Quito | Pichincha | A | 14 | 50,948,310.06 | 4.75% | 18.95% |
| 3 | Quito | Pichincha | D | 8 | 50,481,910.19 | 4.70% | 18.14% |
| 49 | Quito | Pichincha | A | 11 | 43,420,095.78 | 4.04% | 19.35% |
| 46 | Quito | Pichincha | A | 14 | 41,896,062.12 | 3.90% | 19.32% |
| 48 | Quito | Pichincha | A | 14 | 35,933,130.27 | 3.35% | 21.32% |
| 51 | Guayaquil | Guayas | A | 17 | 32,911,489.54 | 3.07% | 20.12% |
| 8 | Quito | Pichincha | D | 8 | 30,494,286.93 | 2.84% | 19.93% |
| 50 | Ambato | Tungurahua | A | 14 | 28,653,020.62 | 2.67% | 20.65% |

**Bottom 10 Stores by Total Sales:**

| Store | City | State | Type | Cluster | Total Sales | Share % | Zero-Sales % |
|---:|---|---|---|---:|---:|---:|---:|
| 52 | Manta | Manabi | A | 11 | 2,696,169.73 | 0.25% | 93.54% |
| 22 | Puyo | Pastaza | C | 7 | 4,090,201.74 | 0.38% | 68.55% |
| 32 | Guayaquil | Guayas | C | 3 | 5,951,796.00 | 0.55% | 39.58% |
| 30 | Guayaquil | Guayas | C | 3 | 7,382,073.66 | 0.69% | 33.94% |
| 35 | Playas | Guayas | C | 3 | 7,676,679.42 | 0.72% | 39.12% |
| 26 | Guayaquil | Guayas | D | 10 | 7,755,121.89 | 0.72% | 30.92% |
| 42 | Cuenca | Azuay | D | 2 | 8,945,767.89 | 0.83% | 62.22% |
| 21 | Santo Domingo | Santo Domingo de los Tsachilas | B | 6 | 9,255,505.91 | 0.86% | 61.30% |
| 10 | Quito | Pichincha | C | 15 | 9,613,905.74 | 0.90% | 33.16% |
| 29 | Guayaquil | Guayas | E | 10 | 9,725,157.70 | 0.91% | 57.22% |

Note that **Store 52** is a large-format Type `A` store (Cluster 11, same as top-performing Stores 45 and 49) that ranks last in cumulative sales largely because its **first observed positive-sales date is `2017-04-20`**. Five of the bottom 10 stores (52, 22, 42, 21, 29) have late first observed positive-sales dates and `> 57%` zero-sales rates.

### Product-Family Concentration (33 Families, 90,936 Rows Each)

- **Top 5 families combined:** **845,130,903.56 (78.72%)**
- **Top 10 families combined:** **998,929,695.48 (93.04%)**
- **Bottom 10 families combined:** **2,495,376.00 (0.23%)**

| Rank | Top 10 Families | Total Sales | Share % | Bottom 10 Families | Total Sales | Share % |
|---:|---|---:|---:|---|---:|---:|
| 1 | `GROCERY I` | 343,462,734.89 | 31.99% | `AUTOMOTIVE` | 554,822.00 | 0.0517% |
| 2 | `BEVERAGES` | 216,954,486.00 | 20.21% | `LAWN AND GARDEN` | 548,842.00 | 0.0511% |
| 3 | `PRODUCE` | 122,704,684.68 | 11.43% | `PET SUPPLIES` | 356,584.00 | 0.0332% |
| 4 | `CLEANING` | 97,521,289.00 | 9.08% | `BEAUTY` | 337,893.00 | 0.0315% |
| 5 | `DAIRY` | 64,487,709.00 | 6.01% | `SCHOOL AND OFFICE SUPPLIES` | 269,316.00 | 0.0251% |
| 6 | `BREAD/BAKERY` | 42,133,945.58 | 3.92% | `MAGAZINES` | 266,359.00 | 0.0248% |
| 7 | `POULTRY` | 31,876,004.47 | 2.97% | `HARDWARE` | 103,470.00 | 0.0096% |
| 8 | `MEATS` | 31,086,468.40 | 2.90% | `HOME APPLIANCES` | 41,601.00 | 0.0039% |
| 9 | `PERSONAL CARE` | 24,592,051.00 | 2.29% | `BABY CARE` | 10,051.00 | 0.0009% |
| 10 | `DELI` | 24,110,322.47 | 2.25% | `BOOKS` | 6,438.00 | 0.0006% |

The extreme revenue skew has a direct metric implication: volume-weighted errors (e.g., RMSE/MAE) are dominated by `GROCERY I`, `BEVERAGES`, `PRODUCE`, and `CLEANING`, whereas scale-invariant/log metrics (e.g., RMSLE) give substantial weight to tiny, intermittent families like `BOOKS` and `BABY CARE`.

---

## 5. Weekly, Monthly, and Yearly Seasonality

Seasonality outputs are sourced directly from `ml/analyze_seasonality.py`, `ml/reports/weekday_sales_analysis.csv`, `ml/reports/monthly_seasonality_analysis.csv`, and `ml/reports/yearly_sales_analysis.csv`.

### Daily Sales Trend Overview

![Daily Total Retail Sales](daily_sales_trend.png)

The daily trend displays four prominent visual features: (1) a sustained upward trajectory from 2013 to 2017, (2) sharp annual drops near zero on **January 1**, (3) distinct multi-month step-down blocks during **2014–early 2015** (traced in Section 10 to `PRODUCE` and `BEVERAGES`), and (4) recurring December holiday peaks plus sharp 2016–2017 spikes.

### Weekly Seasonality (`weekday_sales_analysis.csv`)

![Average Daily Sales by Weekday](weekday_sales.png)

| Day of Week | Observed Days | Average Total Daily Sales | Index vs. Thursday Trough |
|---|---:|---:|---:|
| Monday | 241 | 617,542.70 | 1.22× |
| Tuesday | 242 | 569,926.06 | 1.13× |
| Wednesday | 240 | 593,244.56 | 1.17× |
| Thursday | 240 | 505,269.20 | 1.00× |
| Friday | 240 | 579,574.30 | 1.15× |
| Saturday | 241 | 772,205.60 | 1.53× |
| Sunday | 240 | 825,218.10 | 1.63× |

- **Strong weekend effect:** Sunday sales are **63.32% higher** than Thursday; Saturday is **52.83% higher**.
- **Mid-week pattern:** Monday rebounds above Tuesday–Friday (likely reflecting restocking/post-weekend purchasing or Monday holidays), while Thursday is consistently the lowest-volume day.

### Monthly Seasonality (`monthly_seasonality_analysis.csv`)

![Average Daily Sales by Calendar Month](monthly_seasonality.png)

| Month | Avg Total Daily Sales | Month | Avg Total Daily Sales |
|---|---:|---|---:|
| January | 609,304.20 | July | 666,858.50 |
| February | 571,895.25 | August | 600,520.70 |
| March | 627,280.56 | September | 645,614.00 |
| April | 604,454.10 | October | 645,809.50 |
| May | 609,026.70 | November | 669,464.94 |
| June | 630,111.40 | December | 808,565.30 |

- **December surge:** Averages **808,565.30/day**, **41.38% higher** than February (**571,895.25/day**), even though Dec 25 is absent from the data.
- **Note on partial coverage:** August's average (**600,520.70**) includes only **15 days** of 2017 (`2017-08-01`–`2017-08-15`), and September–December reflect only four years (2013–2016) rather than five.

### Yearly Sales & Incomplete Calendar Years (`yearly_sales_analysis.csv`)

| Year | Observed Days | Total Recorded Sales | Average Daily Sales | YoY Mean Change | Completeness Note |
|---|---:|---:|---:|---:|---|
| 2013 | 364 | 140,419,020.00 | 385,766.52 | — | Missing `2013-12-25` (1 day) |
| 2014 | 364 | 209,474,240.00 | 575,478.70 | +49.18% | Missing `2014-12-25` (1 day) |
| 2015 | 364 | 240,880,100.00 | 661,758.52 | +14.99% | Missing `2015-12-25` (1 day) |
| 2016 | 365 | 288,654,530.00 | 790,834.31 | +19.50% | Leap year (`2016-02-29` present), missing `2016-12-25` (1 day) |
| 2017 | 227 | 194,217,070.00 | 855,581.80 | +8.19% | **Partial year:** ends `2017-08-15` (misses 138 calendar days, including peak Q4/Dec) |

*(Note: Totals above are `float32`-derived aggregations from `yearly_sales_analysis.csv` and sum to **1,073,644,960.00**, `+7.80` vs. the raw `float64` / exact `Decimal` total of **1,073,644,952.20**.)*

> **Why incomplete calendar years matter:**
> None of the five calendar years contains all 365 (or 366) calendar days. Years 2013–2016 are each missing December 25 (a single closed holiday day, making leap year 2016 show 365 days instead of 366). More critically, **2017 contains only 227 days (62.2% of the year)** and excludes September–December—the highest-volume period. Comparing 2017's *total* sales (**194.22M**) directly against 2016's total (**288.65M**) falsely implies a 32.7% collapse, whereas average daily sales actually *increased* **+8.19%** (and would likely be higher once Q4 is included). Furthermore, the **+49.18%** jump from 2013 to 2014 is inflated by zero-to-active transitions for product families with first observed positive-sales dates in January 2014 (Section 3) and the start of promotions.

---

## 6. Promotion and Sales Relationships

Based on `ml/explore_dataset.py`, `ml/analyze_sales_relationships.py`, `ml/reports/family_promotion_analysis.csv`, and `ml/reports/promotion_sales_comparison.csv`:

### Overall Promotion Metrics

| Metric | Training Set (`train.csv`) | Test Set (`test.csv`) |
|---|---:|---:|
| Rows with `onpromotion > 0` | 611,329 (20.37%) | 12,569 (44.08%) |
| Total `onpromotion` count | 7,810,622 | 198,597 |
| Max `onpromotion` in single row | 741 | — |
| Avg sales — No promotion | 158.25 (median: 3.00) | N/A |
| Avg sales — With promotion | 1,137.69 (median: 373.00) | N/A |

### Rapid Promotion Rollout Over Time

| Year | Records with `onpromotion > 0` | Total Promotion Units | Mean Row Sales |
|---|---:|---:|---:|
| 2013 | 0.00% | 0 | 216.48 |
| 2014 | 10.02% | 459,114 | 322.94 |
| 2015 | 20.86% | 1,087,275 | 371.36 |
| 2016 | 35.05% | 3,514,584 | 443.79 |
| 2017 (partial) | 45.26% | 2,749,649 | 480.12 |

Notice that `test.csv`'s promotion prevalence (**44.08%**) aligns closely with **2017 (45.26%)**, confirming a structural shift toward far heavier promotion usage relative to 2013–2015.

### Selected Family-Level Promotion Comparisons (`family_promotion_analysis.csv` & `promotion_sales_comparison.csv`)

Across all **32 families** that ever ran promotions (**32 / 32**), promoted rows show higher average sales than non-promoted rows. Only **`BOOKS`** had zero promotions (`0 / 90,936`).

| Product Family | Promo % | Promo Units | Non-Promo Avg Sales | Promo Avg Sales | Difference |
|---|---:|---:|---:|---:|---:|
| `GROCERY I` | 62.56% | 1,914,801 | 2,717.72 | 4,411.00 | +1,693.28 |
| `BEVERAGES` | 56.86% | 906,958 | 1,292.27 | 3,215.50 | +1,923.23 |
| `CLEANING` | 54.87% | 661,157 | 868.38 | 1,240.21 | +371.83 |
| `DAIRY` | 50.57% | 728,707 | 479.81 | 933.34 | +453.53 |
| `DELI` | 43.41% | 583,316 | 221.76 | 321.67 | +99.90 |
| `BREAD/BAKERY` | 42.77% | 331,289 | 379.51 | 575.49 | +195.97 |
| `PERSONAL CARE` | 42.04% | 246,928 | 220.88 | 338.75 | +117.87 |
| `PRODUCE` | 33.85% | 1,117,921 | 792.10 | 2,438.22 | +1,646.12 |
| `SCHOOL AND OFFICE SUPPLIES` | 4.46% | 14,565 | 1.02 | 44.53 | +43.51 |
| `BABY CARE` | 0.06% | 53 | 0.11 | 1.66 | +1.55 |
| `BOOKS` | 0.00% | 0 | 0.07 | N/A | N/A |

> **Correlation vs. Causation Warning:**
> The raw 7.2× difference between promoted (**1,137.69**) and non-promoted (**158.25**) average sales is **strongly confounded and must NOT be interpreted as a causal promotion lift**:
> 1. **Temporal confounding:** 2013 had **0.00%** promotions (lowest sales baseline), while 2016–2017 had **35–45%** promotions (highest sales baseline with more stores and product families recording positive sales).
> 2. **Category mix confounding:** High-volume staples (`GROCERY I`, `BEVERAGES`, `CLEANING`, `DAIRY`) are promoted >50% of the time, whereas low-volume categories (`BOOKS`, `BABY CARE`, `HARDWARE`, `HOME APPLIANCES`) are promoted <0.15% of the time.
> 3. **Reverse/strategic timing:** Retailers disproportionately schedule promotions on peak shopping periods (weekends, paydays, holidays, back-to-school for `SCHOOL AND OFFICE SUPPLIES`).
> 4. **Store/family lifecycle:** Leading zero-sales rows (prior to a store's or family's first observed positive-sales date) necessarily carry `onpromotion == 0`, dragging down the non-promoted mean.

---

## 7. Transactions and Sales Relationships

Based on `ml/analyze_sales_relationships.py`, `ml/analyze_store_transactions.py`, `ml/analyze_transaction_coverage.py`, and their corresponding CSVs/chart:

![Store Transactions vs Daily Sales](transactions_vs_sales.png)

### Global Coverage & Relationship (`transaction_sales_relationship.csv`)

- **Key uniqueness & matched coverage:** `(date, store_nbr)` keys are unique and matched records have a **1-to-1 correspondence**, but overall transaction coverage is **91.81%** (not complete): **83,488 / 90,936** store-date pairs match, while **7,448** are missing (**7,330** with zero sales; **118** with positive sales).
- **Transaction distribution (`transactions.csv`):** mean **1,694.60**, std **963.29**, min **5**, Q1 **1,046**, median **1,393**, Q3 **2,079**, max **8,359**.
- **Global correlation (store-date level):** Pearson **`r = 0.8374`**, Spearman **`r = 0.8175`**.

| Transaction Quintile | Records | Avg Transactions | Avg Store Daily Sales |
|---|---:|---:|---:|
| `(4.999, 961.0]` | 16,736 | 749.30 | 5,309.04 |
| `(961.0, 1260.0]` | 16,687 | 1,120.07 | 8,119.70 |
| `(1260.0, 1590.0]` | 16,690 | 1,403.87 | 10,667.89 |
| `(1590.0, 2341.6]` | 16,677 | 1,909.80 | 14,323.42 |
| `(2341.6, 8359.0]` | 16,698 | 3,291.87 | 25,751.50 |

The quintile progression is strictly monotonic: average daily sales rise nearly **4.9×** from the lowest to the highest transaction quintile. The scatter plot also reveals clear **high-sales / moderate-transaction outliers** above 100,000 sales—verified below as bulk single-store spikes:

| Store | Date | Store Daily Sales | Transactions | Context |
|---:|---|---:|---:|---|
| 2 | `2016-05-02` | 136,457.43 | 1,905 | Driven by `GROCERY I` spike of **124,717.00** |
| 20 | `2016-04-21` | 117,725.10 | 1,692 | Driven by `GROCERY I` spike of **87,438.52** (5 days post-earthquake) |
| 45 | `2016-04-18` | 114,144.38 | 3,895 | Driven by `GROCERY I` spike of **76,090.00** (2 days post-earthquake) |
| 39 | `2016-10-07` | 102,862.54 | 1,295 | Driven by `MEATS` spike of **89,576.36** |

### Store-Level Validation (`store_transaction_validation.csv`)

Computing correlations separately within each store strips away cross-store size differences and reveals far greater heterogeneity:
- **Per-store Pearson `r` summary (`n = 54`):** mean **0.5793**, std **0.1939**, min **0.0587**, Q1 **0.4239**, median **0.5859**, Q3 **0.7603**, max **0.9024**.

| Extreme Group | Store | Matched Dates | Coverage % | Pearson `r` |
|---|---:|---:|---:|---:|
| **Lowest `r`** | 23 | 1,677 | 99.58% | 0.0587 |
| **Lowest `r`** | 18 | 1,566 | 92.99% | 0.2223 |
| **Lowest `r`** | 24 | 1,577 | 93.65% | 0.2243 |
| **Lowest `r`** | 8 | 1,676 | 99.52% | 0.3217 |
| **Lowest `r`** | 2 | 1,677 | 99.58% | 0.3327 |
| **Highest `r`** | 53 | 1,167 | 69.30% | 0.9024 |
| **Highest `r`** | 25 | 1,615 | 95.90% | 0.8516 |
| **Highest `r`** | 52 | 118 | 7.01% | 0.8478 |
| **Highest `r`** | 42 | 720 | 42.76% | 0.8371 |
| **Highest `r`** | 28 | 1,677 | 99.58% | 0.8240 |

Notice the dramatic contrast between global (`r = 0.8374`) and within-store (`median r = 0.5859`): much of the global correlation reflects *between-store scale* (large stores naturally have both high traffic and high sales). Within a single store, basket size changes heavily decouple sales from transaction counts (especially at Store 23, `r = 0.0587`).

### Coverage Windows & Interior Gaps (`transaction_date_coverage.csv`)

- **Stores with late first transaction dates (8 stores starting after `2013-01-02`):** Store `52` (`2017-04-20`, **7.01%** coverage, 118 dates, 0 interior missing dates), `22` (`2015-10-09`, 39.85%), `42` (`2015-08-21`, 42.76%), `21` (`2015-07-24`, 44.42%), `29` (`2015-03-20`, 51.90%), `20` (`2015-02-13`, 53.98%), `53` (`2014-05-29`, 69.30%), and `36` (`2013-05-09`, 92.10%).
- **Store 25** is the only store starting on `2013-01-01` (all other early stores start `2013-01-02`).
- **Stores with the most interior missing dates** (between their first and last transaction date, including the 4 missing Dec 25 calendar days): Store `18` (**121**), `24` (**110**), `25` (**73**), `12` (**71**), `14` (**49**), `30` (**32**), `43` (**15**), `17` (**13**). Note that interior missing dates reflect closures/temporary renovations as well as sporadic reporting gaps.

> **Forecasting implication (leakage):** Because `transactions.csv` only covers `2013-01-01`–`2017-08-15`, contemporaneous transactions are **not available at prediction time** for `test.csv`. Transactions are useful for understanding demand drivers or constructing *strictly lagged/historical* features, never contemporaneous predictors.

---

## 8. Holiday Impact Analysis

Synthesized from `ml/analyze_holiday_impact.py` and the eight holiday CSV outputs in `ml/reports/`.

### Raw Holiday Calendar (`holidays_events.csv`, 350 Rows, 312 Unique Dates)

- **By `type`:** `Holiday` (221), `Event` (56), `Additional` (51), `Transfer` (12), `Bridge` (5), `Work Day` (5).
- **By `locale`:** `National` (174), `Local` (152), `Regional` (24).
- **By `transferred`:** `False` (338), `True` (12).
- **Effective store-day mapping (`refined_holiday_sales_analysis.csv`, `n = 90,936` store-days):** Excluding `transferred == True` records and matching each holiday's `locale` to affected stores yields **4,598** `is_holiday` store-days (**5.06%**), **2,970** `is_event` store-days (**3.27%**), **270** `is_work_day` store-days (**0.30%**), and **83,216** ordinary store-days. Overlap occurs on **116** (`is_holiday & is_event`) and **2** (`is_holiday & is_work_day`) store-days.

### Category & Holiday-Type Summary (`holiday_category_summary.csv` & `holiday_type_sales_analysis.csv`)

| Store-Day Category | Average Store Daily Sales | Difference vs. Ordinary |
|---|---:|---:|
| Ordinary store-days | 11,618.30 | Baseline |
| Holiday store-days | 13,974.51 | +20.28% |
| Event store-days | 14,025.81 | +20.72% |
| Work Day store-days | 12,281.20 | +5.71% |

*(Note: Unrefined naive holiday flagging in `holiday_sales_analysis.csv` produced **13,836.36** vs. **11,618.30**.)*

Breaking down by exact combined `holiday_type` labels reveals huge heterogeneity:
- Highest means: **`Event, Holiday`** (`n = 62`, mean **21,049.68**), **`Additional, Event`** (`n = 54`, **19,836.90**), **`Additional`** (`n = 1,558`, **17,143.28**), **`Additional, Bridge`** (`n = 54`, **16,149.97**), **`Transfer`** (`n = 381`, **15,639.80**), **`Bridge`** (`n = 108`, **14,039.18**), **`Event`** (`n = 2,854`, **13,763.27**).
- Lower means: **`Work Day`** (`n = 268`, **12,244.65**), pure **`Holiday`** (`n = 2,367`, **11,267.90**—actually *below* ordinary store-days overall because pure holidays include New Year's Day closures and mid-week local holidays).

### Controlling for Store & Weekday (`holiday_weekday_comparison.csv` vs. `within_store_weekday_holiday_comparison.csv`)

| Weekday | Naive Holiday Diff % | Within-Store Pairs (`n`) | Within-Store Mean Diff % | Within-Store Median Diff % |
|---|---:|---:|---:|---:|
| Thursday | +32.11% | 54 | +38.41% | +35.36% |
| Wednesday | +26.89% | 54 | +36.49% | +32.23% |
| Monday | +35.72% | 54 | +30.84% | +29.58% |
| Friday | +19.50% | 54 | +25.30% | +19.10% |
| Tuesday | +30.32% | 54 | +18.64% | +17.48% |
| Saturday | +3.01% | 54 | +6.40% | +5.14% |
| Sunday | −3.96% | 54 | −0.71% | +3.92% |

Across all **378 comparable `(store_nbr, weekday)` groups** (`within_store_holiday_comparison.csv`), holidays average **+22.20%** higher sales (median **+17.14%**, std **32.08%**, min **−100.00%**, max **+176.85%**).

Key nuances behind the extremes:
- **Weekday interaction:** Holidays falling on normally quiet weekdays (Mon–Fri) see **+18.6% to +38.4%** mean store-level uplifts, whereas weekend holidays show minimal lift (Saturday **+6.40%**, Sunday mean **−0.71%**, median **+3.92%**).
- **Artifact check (`−100.00%` min):** All four **`−100.00%`** values belong to **Store 52** (Sunday, Tuesday, Wednesday, Thursday), whose first observed positive-sales date is `2017-04-20` and which therefore had `0.00` sales on all prior holiday occurrences of those weekdays.
- **Tourist/destination exception (`+176.85%` max):** **Store 25** accounts for four of the top five holiday uplifts (Thu **+176.85%**, Wed **+156.72%**, Fri **+150.11%**, Mon **+122.67%**) and stays open on Jan 1 when nearly all other stores close.

> **Correlation vs. Causation Warning:** Observed holiday lifts combine genuine holiday demand with category mix, possible payday timing, pre-holiday shopping (`Additional` days include Christmas Eve/Black Friday-style dates), and post-closure substitution. Store-specific and type-specific effects are essential; a single global `is_holiday` boolean masks opposing directions (`Additional` **+47.6%** vs. pure `Holiday` **−3.0%** vs. Jan 1 near-zero).

---

## 9. Oil Price Analysis

Based on `ml/analyze_oil_impact.py`, `ml/reports/missing_oil_dates.csv`, `ml/reports/daily_sales_oil_analysis.csv`, and `ml/reports/monthly_sales_oil_analysis.csv`:

### WTI Oil Price Summary (`oil.csv`, `dcoilwtico`)

| Statistic | Value |
|---|---:|
| Total rows (`2013-01-01` to `2017-08-31`) | 1,218 |
| Non-missing observations | 1,175 |
| Missing observations | 43 (3.53%) |
| Mean / Std | 67.71 / 25.63 |
| Min | 26.19 (`2016-02-11`) |
| 25% / Median / 75% | 46.40 / 53.19 / 95.66 |
| Max | 110.62 (`2013-09-06`) |
| Test-period rows (`2017-08-16`–`2017-08-31`) | 12 (0 missing) |

All **43 missing dates** in `oil.csv` fall on weekdays—predominantly **Monday (23)**, **Friday (9)**, and **Thursday (7)**, plus Tuesday (2) and Wednesday (2)—matching U.S. market holidays when WTI crude prices are not published.

### Sales vs. Oil Price Correlation — Global vs. Within-Year

| Comparison Level | Observations (`n`) | Pearson `r` | Spearman `r` |
|---|---:|---:|---:|
| **Daily (all matched train dates)** | 1,163 | **−0.7050** | **−0.6603** |
| **Monthly averages** | 56 | **−0.7796** | **−0.7093** |
| Within-year daily: **2013** | 252 | +0.0640 | — |
| Within-year daily: **2014** | 252 | −0.6804 | — |
| Within-year daily: **2015** | 252 | −0.4188 | — |
| Within-year daily: **2016** | 252 | +0.1551 | — |
| Within-year daily: **2017 (partial)** | 155 | +0.0794 | — |

| Year | Avg Oil Price (USD) | Avg Matched Daily Sales | Within-Year Daily `r` |
|---|---:|---:|---:|
| 2013 | 97.98 | 342,784 | +0.0640 |
| 2014 | 93.17 | 516,890 | −0.6804 |
| 2015 | 48.66 | 597,081 | −0.4188 |
| 2016 | 43.29 | 715,085 | +0.1551 |
| 2017 | 49.39 | 772,293 | +0.0794 |

> **Correlation vs. Causation Warning (Trend Confounding):**
> Although Ecuador is an oil-exporting economy—making macroeconomic sensitivity plausible—the headline negative correlations (**−0.7050** daily, **−0.7796** monthly) **do NOT prove that falling oil prices cause higher retail sales**. Instead, they are heavily driven by **opposing secular trends**: WTI collapsed from **\$105.79** (June 2014) to **\$30.32** (February 2016) during the exact same window that chain-wide retail sales expanded rapidly alongside more stores and product families recording positive sales and heavier promotion rollout. Once examined *within individual years*, the correlation flips **positive** in 2013 (**+0.0640**), 2016 (**+0.1551**), and 2017 (**+0.0794**). Any model fed raw oil prices risks learning a spurious inverse relationship if trend is not controlled.

---

## 10. Unusual Sales Patterns and `BOOKS` Investigation

### Extreme Daily Totals (High & Low Outliers)

| Rank | Top 10 Highest Daily Sales | Total Sales | Bottom 10 Lowest Daily Sales | Total Sales |
|---:|---|---:|---|---:|
| 1 | `2017-04-01` (Sat) | 1,463,083.96 | `2013-01-01` (Tue — New Year) | 2,511.62 |
| 2 | `2017-01-02` (Mon) | 1,402,306.37 | `2014-01-01` (Wed — New Year) | 8,602.07 |
| 3 | `2017-06-04` (Sun) | 1,376,511.52 | `2017-01-01` (Sun — New Year) | 12,082.50 |
| 4 | `2016-04-18` (Mon — EQ+2) | 1,345,920.60 | `2015-01-01` (Thu — New Year) | 12,773.62 |
| 5 | `2017-05-01` (Mon) | 1,306,699.37 | `2016-01-01` (Fri — New Year) | 16,433.39 |
| 6 | `2017-07-02` (Sun) | 1,296,379.22 | `2013-01-24` (Thu) | 247,245.69 |
| 7 | `2016-12-23` (Fri — Pre-Xmas) | 1,282,145.52 | `2013-03-14` (Thu) | 247,541.42 |
| 8 | `2016-12-04` (Sun) | 1,276,195.04 | `2013-01-10` (Thu) | 258,982.00 |
| 9 | `2016-04-17` (Sun — EQ+1) | 1,271,833.74 | `2013-01-29` (Tue) | 264,488.82 |
| 10 | `2016-05-01` (Sun) | 1,270,121.21 | `2013-06-27` (Thu) | 266,525.46 |

Notice the recurring **observed beginning-of-month spikes** (`2017-04-01`, `2017-01-02`, `2017-05-01`, `2017-07-02`, `2016-05-01`; payday effects are a possible explanation, though the dataset contains no direct payday indicator), the **pre-Christmas surge** (`2016-12-23`), and **all five January 1 closures** occupying the bottom five slots (all `< 16,500`, vs. `> 247,000` for the next lowest day).

### April 2016 Earthquake Period (`Terremoto Manabi`)

`holidays_events.csv` explicitly records **31 national `Event` rows** labeled `Terremoto Manabi` through `Terremoto Manabi+30` beginning **`2016-04-16`**. Observed daily sales rose sharply in coincidence with this event (the dataset records only the temporal coincidence and does not establish emergency or relief stocking as the cause):

| Date | Weekday | Total Daily Sales | Context |
|---|---|---:|---|
| `2016-04-14` | Thu | 546,785.21 | Pre-earthquake baseline |
| `2016-04-15` | Fri | 667,606.30 | Pre-earthquake baseline |
| `2016-04-16` | Sat | 862,121.49 | Event date (`Terremoto Manabi`) |
| `2016-04-17` | Sun | 1,271,833.74 | +1 day after event date (elevated observed sales) |
| `2016-04-18` | Mon | 1,345,920.60 | +2 days after event date (4th highest day in dataset) |
| `2016-04-19` | Tue | 1,152,089.21 | Elevated (+3 days) |
| `2016-04-20` | Wed | 1,062,426.29 | Elevated (+4 days) |
| `2016-04-21` | Thu | 1,001,079.78 | Elevated (+5 days) |
| `2016-04-25` | Mon | 680,000.75 | Returning toward baseline |

### Isolated Single-Row Bulk Spikes

The highest individual `(date, store_nbr, family)` sales values are extreme one-day anomalies compared with neighboring days:
- **Store 2, `GROCERY I`, `2016-05-02`:** **124,717.00** (vs. 3,746–6,768 on adjacent days `2016-04-29`–`2016-05-05`; `onpromotion = 59`).
- **Store 39, `MEATS`, `2016-10-07`:** **89,576.36** (vs. 119.62–223.67 on adjacent days `2016-10-04`–`2016-10-10`; `onpromotion = 0`).
- **Store 20, `GROCERY I`, `2016-04-21`:** **87,438.52** (vs. 6,118–10,595 on adjacent days `2016-04-18`–`2016-04-24`; post-earthquake week).
- **Store 45, `GROCERY I`, `2016-04-18`:** **76,090.00** (`onpromotion = 38`).

### Abrupt 2014–2015 `PRODUCE` & `BEVERAGES` Monthly Discontinuities

Inspection of `monthly_sales_oil_analysis.csv` uncovered sharp alternating plateaus between **January 2014 and May 2015**:

| Month | `PRODUCE` Mean | `PRODUCE` Zero % | `BEVERAGES` Mean | `GROCERY I` Mean | `CLEANING` Mean |
|---|---:|---:|---:|---:|---:|
| `2014-01` | 1,937.64 | 15.65% | 2,476.6 | 2,950.0 | 955.6 |
| `2014-02` | **4.35** | **60.05%** | **1,267.7** | 3,102.0 | 942.9 |
| `2014-03` | 2,002.60 | 12.96% | 2,646.5 | 3,313.5 | 1,057.5 |
| `2014-04`–`2014-06` | **4.41–5.43** | **61.23–61.30%** | **1,243.6–1,304.4** | 3,121.1–3,249.0 | 895.1–915.1 |
| `2014-07` | 1,921.16 | 12.49% | 2,494.5 | 3,157.8 | 1,003.2 |
| `2014-08` | **4.94** | **57.41%** | **1,260.0** | 3,287.5 | 941.6 |
| `2014-09`–`2014-12` | 2,019.38–2,188.37 | 11.11–11.73% | 2,610.7–2,995.4 | 3,301.4–4,608.3 | 1,007.7–1,222.9 |
| `2015-01`–`2015-05` | **4.12–6.08** | **58.66–60.27%** | **1,385.9–2,111.2** | 3,320.1–3,807.5 | 1,110.6–1,143.8 |
| `2015-06`–`2015-07` | 2,140.47–2,172.36 | 6.99–7.41% | 2,819.1–2,942.7 | 3,614.4–3,700.3 | 1,090.1–1,100.4 |

During those affected months, `GROCERY I` and `CLEANING` stayed smooth and continuous while `PRODUCE` fell >99.7% (from ~2,000 to ~4–6 mean units) and `BEVERAGES` dropped roughly in half. The underlying business or logging cause is **not documented in the dataset**, so it should be treated purely as an observed historical regime discontinuity—never silently imputed or extrapolated into future months.

### `BOOKS` Product-Family Investigation

`BOOKS` is the smallest and sparsest product family in the dataset (`family_promotion_analysis.csv`, verified directly against `train.csv`):

| Metric | Value |
|---|---|
| Total rows | 90,936 |
| Total sales | **6,438.00** (0.0006% of dataset sales) |
| Mean sales per row | 0.0708 |
| Zero-sales rows | **88,167 (96.96%)** |
| Non-zero rows | 2,769 (3.04%) |
| Promoted rows (`onpromotion > 0`) | **0 (0.00%)** |
| First positive sale | **`2016-10-08`** |
| Last positive sale (in train) | `2017-08-13` |
| Active stores (≥1 positive sale) | **26 / 54** (28 stores have 100% zeros) |

**Yearly and initial monthly trajectory:**

| Year | Total Sales | Non-Zero Rows | Zero % | Active Stores | First 6 Active Months | Sales | Non-Zero Rows |
|---|---:|---:|---:|---:|---|---:|---:|
| 2013 | 0.00 | 0 | 100.00% | 0 | `2016-10` | 1,783.00 | 423 |
| 2014 | 0.00 | 0 | 100.00% | 0 | `2016-11` | 1,309.00 | 530 |
| 2015 | 0.00 | 0 | 100.00% | 0 | `2016-12` | 1,027.00 | 430 |
| 2016 | 4,119.00 | 1,383 | 92.98% | 26 | `2017-01` | 774.00 | 396 |
| 2017 (partial) | 2,319.00 | 1,386 | 88.69% | 26 | `2017-02` | 549.00 | 304 |
| | | | | | `2017-03` | 472.00 | 287 |

Top stores selling `BOOKS` are Store `47` (581 units), `45` (579), `3` (540), `44` (528; max single day 51), and `49` (454). Notice that `BOOKS` exhibits **only ~10 months of active history**, **declining sales volume** after its first observed positive-sales date (`2016-10-08`), **zero promotional observations**, and **complete absence in 28 of 54 stores**.

---

## 11. Key Findings Relevant to Forecasting

1. **Temporal validation over random splits:** Random train/validation splits violate time order, leak future store/family activations, promotions, and trends, and yield wildly optimistic scores. Expanding-window or rolling-origin time-series CV ending near **`2017-08-15`**—matching the **16-day forecast horizon**—is appropriate.
2. **Recent history matters more than 2013–early 2015:** The 2013–2015 era suffers from 0%–21% promotion prevalence, 8 stores and 12 product families with late first observed positive-sales dates, and the severe `PRODUCE`/`BEVERAGES` discontinuities. Models should carefully test training window truncation vs. full-history training with regime indicators.
3. **Strong hierarchical heterogeneity:** Because store sizes, first observed positive-sales dates, local holiday behavior (e.g., Store 25), and family sparsity (`GROCERY I` vs. `BOOKS`) differ by orders of magnitude, global models must explicitly capture `(store_nbr, family)` interactions, store metadata (`city`, `state`, `type`, `cluster`), and scale differences.
4. **Calendar, weekday, and holiday-type structure are core drivers:** Weekly seasonality (Sun vs. Thu: 1.63×), observed beginning-of-month spikes (possibly related to payday timing), December peaks, Jan 1 closures, and *differentiated* holiday effects (`Additional`, `Transfer`, `Bridge`, `Holiday`, `Event`, `Work Day`, plus weekday interaction and `transferred` filtering) carry strong, leak-free predictive signal.
5. **Promotions are known ahead of time:** Unlike `transactions`, `onpromotion` is provided in `test.csv` at levels (**44.08%**) matching 2017 (**45.26%**), making it a legitimate future-known covariate—though models must handle its non-stationary relationship across eras and families.
6. **Zero-sales & non-negative predictions:** Predictions must be constrained to non-negative values. Handling true zeros (intermittent families like `BOOKS`/`BABY CARE` and closed dates) requires keeping zeros intact and evaluating with the target metric aligned to business priorities (scale-sensitive RMSE/MAE vs. log-scale RMSLE).
7. **Earthquake-period & one-day bulk outliers:** Extreme one-day shocks (e.g., Store 2 `GROCERY I` 124,717; Store 39 `MEATS` 89,576; April 2016 earthquake week) can distort squared-error losses and lag features if unaddressed during modeling and validation.

---

## 12. Data Limitations and Potential Modelling Risks

### Data Leakage Risks

| Risk Source | Leakage Mechanism | Mitigation Principle (Design Stage) |
|---|---|---|
| **`transactions.csv`** | Ends `2017-08-15`; **absent in `test.csv`**. Using contemporaneous `transactions` during CV or training produces fake accuracy unavailable in production. | Exclude contemporaneous `transactions`; use only strictly lagged values (`shift ≥ horizon`) or train separate auxiliary forecasts if ever tested. |
| **Target lags & rolling stats** | Using lags `< 16` days without recursive forecasting, or unshifted rolling windows, peeks into the 16-day forecast horizon. | Enforce strict lag horizons (`shift ≥ 16` for direct multi-step models, or proper recursive step-by-step prediction). |
| **Future oil prices (`oil.csv`)** | Although `oil.csv` contains 12 test-period dates in this static benchmark, **in real-world live forecasting future WTI prices are unknown**. Interpolating backward (`bfill`) also leaks future values into past missing dates. | Use only forward-fill (`ffill`) from past dates; carefully decide whether real-time forecasting allows future oil prices. |
| **Target encoding / scalers / imputation** | Computing global means, z-scores, or per-store encodings across the full dataset leaks validation/test distributions into training. | Fit all encoders, scalers, and imputers strictly inside each training fold. |
| **Post-hoc event labels** | Unexpected disasters like `Terremoto Manabi` (31 rows starting `2016-04-16`) are only known *after* occurring, unlike scheduled holidays. | Distinguish predictable calendar holidays from unscheduled shock events during validation. |

### Dataset Limitations & Modelling Risks

- **Incomplete calendar years & missing Christmas:** Dec 25 is absent in every year (2013–2016), and 2017 ends on `2017-08-15` (227 days, no Q4). Exact 365-day year-over-year lag alignment shifts by 1 day around missing Dec 25 dates and leap day `2016-02-29`.
- **Undocumented 2014–2015 discontinuities:** The massive `PRODUCE` and `BEVERAGES` collapses in `2014-02`, `2014-04`–`06`, `2014-08`, and `2015-01`–`05` have no explanatory column in the raw data and can poison annual seasonality estimates if used blindly.
- **Cold-start / short-history entities:** Store `52` (first observed positive-sales date `2017-04-20`, ~4 months history) and `BOOKS` (first observed positive-sales date `2016-10-08`, ~10 months history, zero promotions) lack a full seasonal cycle, creating high variance for store- or family-specific models.
- **Lack of price, stockout, and cannibalization data:** The dataset reports sales *units* (or weight-adjusted quantities) without unit prices, discounts/depth of promotion, inventory stockouts, or competitor activity. Zero sales on a promoted row (17 observed cases) or sharp sales jumps cannot be attributed to price cuts vs. stockouts.
- **Non-stationary covariate distributions:** Promotion prevalence jumped from **0% to 45%**, oil shifted from **~\$98 to ~\$49**, and the count of stores with observed positive sales grew from **46** (by early 2013) to **54** (by 2017) over 4.6 years. Models that assume stationarity risk systematic bias.
- **Correlation vs. causation across EDA:** Strong associations documented in Sections 6 (promotions), 8 (holidays), and 9 (oil prices) are *observational* and confounded by time trends, store expansion, and product mix. They should be used for predictive evaluation under strict temporal CV—not for causal claims or ROI/price-elasticity decisions.
