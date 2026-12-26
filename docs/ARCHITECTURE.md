# Phase 01 Architecture

Phase 01 uses a small ETL architecture with a FastAPI data service and a Streamlit dashboard.

## Main components

- `api/main.py`: serves Parquet data through authenticated API endpoints.
- `src/extract.py`: retrieves chronological API batches or reads a local CSV.
- `src/schemas.py`: validates raw and processed records; rejected rows are quarantined.
- `src/clean.py`: removes invalid records, handles sensor values, and builds the target.
- `src/features.py`: creates sensor deviation and rolling-window features.
- `src/eda.py`: generates exploratory data analysis visualizations.
- `src/load.py`: saves processed results to CSV and SQLite.
- `app.py`: provides the Streamlit dashboard.

## Data flow

1. Pump sensor data is stored in chronological Parquet partitions.
2. FastAPI exposes file, batch, and paginated-record endpoints.
3. The pipeline extracts data and validates incoming records.
4. Cleaning and target creation are followed by output validation.
5. Feature engineering prepares the final dataset.
6. EDA results are displayed in the dashboard.
7. Processed data is saved as CSV and SQLite when saving is enabled.

The pipeline can also accept a CSV source for offline runs. This document describes the current Phase 01 code structure.
