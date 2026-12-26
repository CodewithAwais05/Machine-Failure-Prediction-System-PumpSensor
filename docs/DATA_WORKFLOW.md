# Phase 01 Data Processing Workflow

This guide describes the workflow coordinated by `src/pipeline.py`.

## 1. Extraction

The default pipeline input is an authenticated FastAPI service. The client requests a chronological batch of Parquet partitions and reads records in pages. A following partition may be fetched as look-ahead context for target calculation. For offline runs, a CSV file can be supplied instead.

Initial input checks reject empty data, duplicate column names, and missing required columns. Unnamed columns are removed.

## 2. Exploratory analysis before cleaning

When figure generation is enabled, the pipeline creates missing-value, distribution, and boxplot views of the extracted data.

## 3. Raw input validation

`src/schemas.py` applies the Pydantic raw-record contract to timestamps, machine status, and sensor readings. Empty sensor readings are allowed at this stage for the cleaning process to handle.

Invalid rows are recorded in a quarantine table with the validation stage, source file when available, row index, and reason.

## 4. Cleaning

`src/clean.py` standardizes column names, checks required columns, drops configured dead sensors and duplicate rows, parses and sorts timestamps, and removes invalid dates and duplicate timestamps. It normalizes machine-status values and removes invalid statuses.

The cleaning step builds the configured binary failure target, converts sensor columns to numeric values, and marks sentinel, infinite, and out-of-range readings as missing. IQR outliers are identified among NORMAL-operation rows only. Missing readings are filled using interpolation, machine-status medians, and a global-median fallback.

A cleaning report records counts and details from these operations.

## 5. Validation after cleaning

The cleaned data is checked against the Pydantic machine-record contract. Raw-input and post-cleaning rejections are combined in the pipeline result.

## 6. Feature engineering

`src/features.py` calculates sensor z-scores against a NORMAL-operation reference baseline. It adds mean and maximum absolute deviation, the number of sensors beyond three standard deviations, the number of zero-valued sensors, and rolling mean and standard deviation of mean absolute deviation.

## 7. Exploratory analysis after cleaning

The pipeline selects sensors most correlated with the target. When figure generation is enabled, it creates plots for missing values, distributions, boxplots, correlations, class balance, and machine-status distribution.

## 8. Saving

When `save=True`, `src/load.py` writes the engineered dataframe to the configured processed CSV file and a SQLite table.

## Main implementation files

| File | Responsibility |
|---|---|
| `src/pipeline.py` | Coordinates the complete ETL and EDA workflow. |
| `src/extract.py` | Reads API batches or CSV input and performs initial checks. |
| `src/schemas.py` | Defines Pydantic validation contracts and quarantine handling. |
| `src/clean.py` | Cleans time-series data and builds the failure target. |
| `src/features.py` | Creates sensor deviation and rolling features. |
| `src/eda.py` | Produces exploratory analysis plots and correlation information. |
| `src/load.py` | Saves processed data to CSV and SQLite. |

This document describes the existing implementation and does not change pipeline behavior.
