# Phase-01 local update — December 2026

This update completes the three requested Phase-01 items in the source code:

1. **Authenticated API integration:** Streamlit/pipeline calls the local FastAPI service using `X-API-Key`; the sidebar checks API reachability and whether the configured key is accepted.
2. **New chronological batch on each run:** `/v1/batch` rotates through contiguous, timestamp-ordered Parquet partitions. The Streamlit button requests the next batch; it does not randomly sample individual rows.
3. **Dashboard refresh and monitoring:** each successful run refreshes ETL + EDA, displays batch/run details, and adds the run to a session history table (latest 20 runs) on the Data & Report page.

## Important data/label detail

The source data is historical and static (2018). A new run means a **different subset of the existing historical dataset**, not new live sensor readings.

The API also fetches the next partition as *look-ahead context* so the final rows of the selected batch can receive the correct 24-hour early-warning labels. Those context rows are not included in the displayed/cleaned batch. When a batch reaches the very end of the complete dataset and no following partition exists, the final 24 hours are excluded because their future labels cannot be known.

## Apply locally

1. Keep a backup of your current `Phase-01` folder.
2. Extract this ZIP directly into your existing `Phase-01` folder and allow the updated source files to replace the old source files.
3. Do **not** replace your `.env` file. This ZIP intentionally does not contain `.env`, API keys, CSV/Parquet data, or your virtual environment.
4. Confirm the 25 files `sensor_part_01.parquet` through `sensor_part_25.parquet` remain in `data/raw/`.
5. In Git Bash, from the project folder with your `venv` active, run:

```bash
python -m pip install -r requirements.txt
python -m pytest -q
```

6. Start the API in Terminal 1:

```bash
uvicorn api.main:app --host 127.0.0.1 --port 8000
```

7. Start Streamlit in Terminal 2:

```bash
streamlit run app.py
```

The `.env` file should contain your own `PUMP_API_KEY` and `PUMP_API_BASE_URL=http://127.0.0.1:8000`. Never paste your real key into chat or screenshots.

## Expected local behavior

- The sidebar reports whether the API is online, whether the key is accepted, and how many Parquet files the API sees.
- The first default run selects partitions 01–05 and uses partition 06 only as look-ahead context.
- Clicking **Run pipeline with next chronological batch** requests the next window (normally partitions 06–10, then 11–15, etc.).
- The top of the dashboard shows the batch number, run ID, selected row count, context row count, and analyzed timestamp range.
- The Data & Report page shows the latest 20 successful runs in the current Streamlit session.

## Verification note

Python syntax compilation passed for the updated source tree, and the look-ahead target-label check passed. The full pytest suite could not be executed in the build environment because `pyarrow` is not installed there. Run the test command above in your project `venv`, where the project's requirements should be installed.

No GitHub commits, pushes, or deployments were made.
