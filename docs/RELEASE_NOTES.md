# Phase 01 Release Notes

## Scope
Phase 01 focuses on pump-sensor data extraction, validation, cleaning, feature engineering, and exploratory data analysis (EDA).

## Included
- Authenticated FastAPI access to chronological Parquet data, with paginated record retrieval.
- Pydantic validation for raw input and cleaned output, with rejected-row details retained in the pipeline result.
- Time-series-aware cleaning and sensor feature engineering.
- Streamlit dashboard pages for data exploration and risk inference.
- Optional saving of processed data to CSV and SQLite.
- Automated tests and project documentation.

## Outputs
- Processed CSV: `data/processed/clean_features.csv`
- SQLite database: `data/maintenance.db` (table: `pump_sensor_data`)
- EDA plot files can be saved under `outputs/plots/` when figure generation is enabled.

## Notes and limitations
- Quarantine details are returned by the pipeline; the current save step does not write them to a separate file.
- The Streamlit dashboard currently runs the pipeline with figure generation disabled and displays charts in the app.
- Phase 01 prepares data for later modelling; it is not the final advanced machine-learning phase.

This file records the existing Phase 01 scope. It does not change application behaviour, model logic, or generated results.
