# Phase 01 Output Files Guide

## Processed data
- Cleaned and feature-engineered records are written to `data/processed/clean_features.csv`.
- The CSV is saved without a pandas index and is overwritten on each saved run.

## SQLite database
- The database path is `data/maintenance.db`.
- The table is named `pump_sensor_data`.
- It stores the final processed dataset for local SQL queries; the table is replaced on each saved run.

## Quarantine records
- Raw-input and post-cleaning validation failures are combined in the pipeline result as `rejected`.
- Details include validation stage, source file, row index, and reason.
- The pipeline reports the total rejected count; quarantine details are not separately written by the current save step.

## EDA plots
- Plot output directory: `outputs/plots/` (PNG files).
- Saved plot names include `missing_before`, `dist_before`, `box_before`, `missing_after`, `dist_after`, `box_after`, `correlation_after`, `class_balance`, and `status_distribution`.
- Plot files are generated when the pipeline runs with figure creation enabled. The Streamlit dashboard currently disables that save path and displays its charts in the app.
