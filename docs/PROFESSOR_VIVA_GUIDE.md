# Phase 01 — Professor Viva & Rubric Guide

This guide maps the implementation to the Phase 01 ETL + EDA rubric. Use the live dashboard and the actual run report for row counts; do not memorize invented counts.

## 1. Extract from the API (1 mark)

The pipeline's normal source is the authenticated FastAPI service.

- Batch endpoint: `GET /v1/batch?file_count=5`
  - `file_count` selects the number of consecutive chronological Parquet partitions.
- Records endpoint: `GET /v1/records?file=<partition>&offset=<row>&limit=5000`
  - `file` selects the partition.
  - `offset` is the pagination start row.
  - `limit` is the maximum page size (the client uses 5,000).
- The API key is sent in the `X-API-Key` header.
- Local credentials are stored in `.env`; Streamlit Cloud credentials belong in Streamlit Secrets. The settings module reads them with pydantic-settings, keeping secrets out of source control.

The client retries transient network errors and HTTP 429/5xx responses with bounded backoff. A 401/403 is an authentication/authorization problem and should be fixed by checking the configured key, not by endlessly retrying.

Useful source files: `src/extract.py`, `src/http_client.py`, `src/settings.py`, `api/`.

## 2. Transform with pandas (1 mark)

The pipeline checks required columns, normalizes types and timestamps, removes duplicate rows/timestamps, handles impossible sentinel readings and outliers, and imputes missing sensor readings. The cleaning report records the actual `rows_in`, `rows_out`, duplicates, missing values and outlier counts for the selected batch.

Use the dashboard's **Before vs After** page and **Cleaning Report** to report the real counts from the run being demonstrated.

Useful source file: `src/clean.py`.

## 3. Validate with Pydantic (1 mark)

`src/schemas.py` defines dynamic Pydantic v2 models derived from `BaseModel`:

- `RawRecord` checks the timestamp, allowed machine status, finite sensor values, sentinel values and configured sensor ranges.
- Sensor fields use `Field(default=None, allow_inf_nan=False)` because an empty sensor value may be repaired during cleaning.
- `MachineRecord` checks the cleaned output, including status constraints, a binary target (`Field(ge=0, le=1)`) and finite numeric sensor values.
- Invalid records are quarantined with their source file, row index and validation reason.

For a live rejected-record demonstration, enable **Simulate dirty data** before running the pipeline. A `-999` sentinel or an out-of-range sensor value is a concrete example of a rejected input.

## 4. Load to CSV (1 mark)

`src/load.py` writes the processed frame using:

```python
df.to_csv(PROCESSED_CSV, index=False)
```

`index=False` prevents pandas from adding the DataFrame index as an extra CSV column. The same function uses SQLite `if_exists="replace"`.

The Streamlit pipeline now persists its normal run. The Streamlit pipeline persists the processed CSV. For a live reload demonstration without changing the dashboard UI, run `python -m scripts.phase01_viva_demo`; it reads the saved file with `pd.read_csv(PROCESSED_CSV)` and prints its shape and first rows. A rerun overwrites the output file; it does not append another copy of the previous batch.

## 5. Structured EDA (1 mark)

Choose a question before showing a plot. Examples:

- Which sensors have the strongest absolute correlation with the early-warning target?
- How does the failure-window rate vary by hour, weekday or month?
- How did missing values and sensor distributions change after cleaning?

Use the dashboard's telemetry, breakdown, distributions, boxplots and correlation plots. For a new live question, use a pandas filter or groupby on the in-memory `final` DataFrame, for example:

```python
final.groupby("machine_status")["breakdown_flag"].agg(["count", "mean"])
```

Explain what the statistic means; do not just point to a chart.

## Live demonstration checklist

1. Run one authenticated API batch and explain the endpoint, parameters, header and response handling.
2. Show the actual input and output row counts in the cleaning report.
3. Enable dirty-data simulation and show a quarantined row and its validation reason.
4. Run `python -m scripts.phase01_viva_demo` and show the persisted CSV reload.
5. Answer one fresh EDA question using a filter or groupby.

Never paste a real API key into a screenshot, README, notebook or viva document.
