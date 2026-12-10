<div align="center">

# Predictive Maintenance and Machine Failure Prediction System

**Phase 1: API extraction, Pydantic validation, ETL + EDA pipeline, baseline failure-risk model and Streamlit dashboard**

Programming for AI · Section C, Artificial Intelligence · Team **NEXORA**

[![Live demo](https://img.shields.io/badge/Live%20demo-Streamlit-FF4B4B?logo=streamlit&logoColor=white)](https://machine-failure-prediction-system-pumpsensor.streamlit.app/)
![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-HistGradientBoosting-F7931E?logo=scikitlearn&logoColor=white)
![Pydantic](https://img.shields.io/badge/Pydantic-v2-E92063?logo=pydantic&logoColor=white)
![Phase](https://img.shields.io/badge/Phase-1%20of%203-6B1E33)

**[Open the live dashboard](https://machine-failure-prediction-system-pumpsensor.streamlit.app/)**

![Dashboard](docs/screenshots/1.png)

</div>

An end-to-end pipeline that downloads raw industrial pump telemetry from the Kaggle API, validates it row by row with Pydantic, cleans and feature-engineers it, explores it with before / after analysis, and estimates the probability that the pump breaks within the next 24 hours. The pipeline runs when the Streamlit app opens, and the dataset is fetched automatically when it is not already on disk.

---

## Table of Contents

1. [Features](#features)
2. [Team](#team)
3. [Dataset and API](#dataset-and-api)
4. [Project Structure](#project-structure)
5. [Quick Start](#quick-start)
6. [How the Pipeline Works](#how-the-pipeline-works)
7. [Exploratory Data Analysis: Findings](#exploratory-data-analysis-findings)
8. [Dashboard Pages](#dashboard-pages)
9. [Results](#results)
10. [Configuration](#configuration)
11. [Baseline Model](#baseline-model)
12. [Testing](#testing)
13. [Limitations and Planned Improvements](#limitations-and-planned-improvements)
14. [Deployment](#deployment)
15. [Troubleshooting](#troubleshooting)
16. [Roadmap](#roadmap)

---

## Features

- **FastAPI service** (`api/main.py`): serves the 25 chronological Parquet partitions in `data/raw/` with an `X-API-Key` header, paged reads, and a rotating `/v1/batch` endpoint.
- **Changing batches:** every pipeline run requests the next contiguous chronological window of partitions; the selected rows are not randomly sampled individual records.
- **Pydantic validation at two points:** the extracted input is checked row by row (`RawRecord`) before cleaning, and the cleaned output is checked before saving (`MachineRecord`).
- **Quarantine, never silent loss:** each rejected row is kept with its source file, row number, field and the constraint it broke.
- **Time-series-aware cleaning:** dead-sensor removal, duplicates, status-aware outlier rules and gap imputation.
- **Healthy-baseline features:** per-sensor z-scores, deviation scores and rolling statistics.
- **Before / after EDA** and an **interactive Streamlit dashboard** with light / dark themes, downloads and a failure-risk page.
- **Persistence:** processed CSV and SQLite database.
- **Automated tests** (`pytest`): coverage for validation, chronological batch rotation, look-ahead labels, retries, status codes, paging and rate limiting.

## Team

| Member | Role | Main contribution |
|---|---|---|
| *[Full name, registration no.]* | *[e.g. Data engineer]* | *[e.g. API extraction, settings, retries]* |
| *[Full name, registration no.]* | *[e.g. Validation and cleaning]* | *[e.g. Pydantic contracts, quarantine]* |
| *[Full name, registration no.]* | *[e.g. EDA and visualisation]* | *[e.g. plots, findings]* |
| *[Full name, registration no.]* | *[e.g. Model and dashboard]* | *[e.g. baseline model, Streamlit app]* |

Team **NEXORA**, Artificial Intelligence, submitted to Mr. Shaban Satti.

## Dataset and API

| | |
|---|---|
| **Origin** | Kaggle: [Pump Sensor Data](https://www.kaggle.com/datasets/nphantawee/pump-sensor-data) (`nphantawee/pump-sensor-data`), one file `sensor.csv` |
| **Size** | 220,320 records, one reading per minute (April to August 2018), one industrial pump |
| **Columns** | `timestamp`, `sensor_00` … `sensor_51` (52 anonymous channels), `machine_status` |
| **Status values** | `NORMAL`, `RECOVERING`, `BROKEN` (only 7 `BROKEN` rows) |
| **Known issues** | `sensor_15` is completely empty; `sensor_50` is missing roughly a third of its values; scattered gaps elsewhere |

### How the data flows

```
sensor.csv (Kaggle)
    │  python -m src.convert_to_parquet        (one time: split by month)
    ▼
data/raw/sensor_part_01.parquet … sensor_part_25.parquet
    │  uvicorn api.main:app --port 8000         (serves the partitions)
    ▼
FastAPI  GET /v1/batch?file_count=5, GET /v1/records?...   (X-API-Key)
    │  src/extract.py → src/pipeline.py          (the pipeline pages through the next chronological window)
    ▼
validate → clean → validate → features → EDA / model / dashboard
```

### The FastAPI service

Start it from the project folder:

```bash
uvicorn api.main:app --port 8000
```

Interactive documentation is generated automatically at `http://127.0.0.1:8000/docs`.

| Method and path | Purpose | Key needed |
|---|---|---|
| `GET /health` | Returns `{"status": "ok"}` | no |
| `GET /v1/files` | Lists every Parquet file with its row count | yes |
| `GET /v1/batch?file_count=5` | Selects the next contiguous chronological window (1–24 partitions) | yes |
| `GET /v1/records?file=sensor_part_01.parquet&offset=0&limit=1000` | One page of rows from one partition, as JSON | yes |

**Parameters of `/v1/records`**

| Parameter | Type | Meaning | Limits |
|---|---|---|---|
| `file` | text | Parquet file name | letters, digits, `-`, `_`, then `.parquet`; no slashes |
| `offset` | integer | Rows to skip | `0` or more |
| `limit` | integer | Rows to return | `1` to `5000` |

**Header:** `X-API-Key: <PUMP_API_KEY>`

**Status codes**

| Code | Meaning |
|---|---|
| `200` | Success |
| `401` | No `X-API-Key` header |
| `403` | Wrong key |
| `404` | File does not exist |
| `422` | Bad parameters (file name, offset, limit) |
| `429` | Too many requests for this key in one minute; the `Retry-After` header says how long to wait |
| `500` | Unexpected server error; logged on the server, the client gets a generic message |
| `503` | The server has no `PUMP_API_KEY` configured |

### How the pipeline calls the API

`src/extract.py` first lists the files, then reads each file page by page (5,000 rows per call) until it has every row. Each call goes through `src/http_client.py`, which retries `429` (honouring `Retry-After`), `500`, `502`, `503`, `504` and connection errors with exponential backoff (2 s, 4 s, 8 s), and stops at once for `401`, `403`, `404` and `422`. After four failed attempts it raises an error that names the status code.

### Keys (`.env`)

The local service uses one secret, and it is not written in application code.

| Variable | Used by | Purpose |
|---|---|---|
| `PUMP_API_KEY` | the API server and the pipeline | protects the FastAPI service; create a long random value |
| `PUMP_API_BASE_URL` | the pipeline and Streamlit dashboard | API address; locally use `http://127.0.0.1:8000` |

Setup: copy `.env.example` to `.env` (Windows: `copy .env.example .env`), then set your own values. `.env` is git-ignored. `src/settings.py` reads them with **pydantic-settings**, and stores the API key as `SecretStr`.

### Target variable

The file has no ready-made label, and 7 failures are far too few to train on directly. The pipeline therefore creates `breakdown_flag`:

| Mode (`TARGET_MODE`) | Meaning |
|---|---|
| `early_warning` *(default)* | `1` if a `BROKEN` event occurs within the next `HORIZON_MIN` minutes (default 1440 = 24 h) |
| `abnormal_state` | `1` if the status is `BROKEN` or `RECOVERING` (detects a state rather than predicting) |

With the default settings, **10,087 of 220,320 records (4.58 %)** fall inside a failure window. `machine_status` is **never** used as a model input because it defines the target.

## Project Structure

```
Machine-Failure-Prediction-System-PumpSensor/
├── .env.example              # template for your keys (copy to .env)
├── .gitattributes
├── .gitignore                # ignores .env, data/, outputs/
├── .streamlit/
│   ├── config.toml           # Streamlit theme
│   └── secrets.toml.example  # keys for Streamlit Cloud
├── api/
│   ├── __init__.py
│   └── main.py               # FastAPI service: auth, status codes, paging, rate limit
├── app.py                    # Streamlit dashboard (entry point)
├── docs/screenshots/         # images for this README
├── LICENSE
├── README.md
├── Report/                   # project report (PDF)
├── requirements.txt
├── scripts/
│   └── make_demo_bad_rows.py # adds a parquet file with bad rows (for the Pydantic demo)
├── src/
│   ├── config.py             # paths, columns, target mode, cleaning and feature settings
│   ├── settings.py           # keys and URLs (pydantic-settings, reads .env)
│   ├── http_client.py        # shared retry logic and status-code policy
│   ├── extract.py            # reads selected chronological batches through the API
│   ├── parquet_store.py      # reads parquet pages on every call (row groups only)
│   ├── schemas.py            # Pydantic contracts (RawRecord, MachineRecord) and quarantine
│   ├── clean.py              # time-series cleaning and target construction
│   ├── features.py           # z-scores, deviation and rolling features
│   ├── eda.py                # Matplotlib plots
│   ├── model.py              # HistGradientBoosting baseline and risk inference
│   ├── load.py               # CSV and SQLite persistence
│   ├── pipeline.py           # orchestrates the whole run
│   ├── theme.py              # dashboard CSS
│   └── assets/motion.js
├── tests/
│   ├── conftest.py
│   ├── helpers.py
│   ├── test_api.py           # FastAPI: status codes, paging, live changes, rate limit, 500
│   └── test_phase1.py        # validation, retries, API client, converter, load
└── data/                     # created at run time (git-ignored)
    ├── raw/sensor.csv        # the Kaggle CSV (downloaded or copied here)
    ├── parquet/              # 2018-04.parquet … 2018-08.parquet + manifest.json
    ├── processed/clean_features.csv
    └── maintenance.db
```

## Quick Start

**Requirements:** Python 3.11+. The 25 Parquet partitions must be present in `data/raw/`.

```bash
# 1. environment
python -m venv .venv
.venv\Scripts\activate            # Windows
# source .venv/bin/activate         # macOS / Linux
pip install -r requirements.txt

# 2. keys
copy .env.example .env              # Windows (macOS / Linux: cp)
#   then open .env and set a long random PUMP_API_KEY
#   PUMP_API_BASE_URL can stay http://127.0.0.1:8000

# 3. confirm the 25 files sensor_part_01.parquet ... sensor_part_25.parquet
#   are present in data/raw/

# 4. start the FastAPI service (keep this terminal open)
uvicorn api.main:app --port 8000

# 5. in a second terminal: start the dashboard
streamlit run app.py
```

Step 3 is needed only once. Steps 4 and 5 run side by side. The dashboard reads the data through the API, so the API must be running.

### Demonstrating validation live

The optional `scripts/make_demo_bad_rows.py` helper can create a small invalid Parquet file for a validation demonstration. Keep demo files separate from the chronological batch partitions; normal extraction deliberately excludes files whose names begin with `demo-`.

### Command-line run (no dashboard)

```bash
python -m src.pipeline
```

Runs the whole pipeline through the API, saves the plots to `outputs/plots/`, writes `data/processed/clean_features.csv` and `data/maintenance.db`, and prints the cleaning report.

### Rerunning the pipeline

- **Parquet API:** each click requests the next chronological partition window; the API advances its batch cursor so the next run uses a different window when multiple windows are available.
- **CSV:** `to_csv(..., index=False)` overwrites `clean_features.csv` on each run. Running it twice gives the same file, not a longer one.
- **SQLite:** `to_sql(..., if_exists="replace")` recreates the table on each run, so no duplicate copies appear.
- **Duplicate rows inside the data** are removed during cleaning (`drop_duplicates`).

## How the Pipeline Works

```
FastAPI ─► Extract ─► Validate input (Pydantic) ─► Clean ─► Validate output (Pydantic) ─► Features ─► Load
                           │                                      │                                 │
                           ▼                                      ▼                                 ▼
                    quarantine table                       quarantine table                 CSV / SQLite
                    (file, row, field, reason)             (file, row, field, reason)       EDA + baseline model
```

1. **Extract** (`extract.py`): requests the next contiguous chronological partition window, reads its pages plus one following partition as look-ahead context, and checks that the expected columns exist. The context partition is used only to construct accurate 24-hour labels and is excluded from the analyzed batch.
2. **Validate input** (`schemas.py`, `RawRecord`): each row must have a real timestamp, a known `machine_status` (case and spaces are allowed; cleaning fixes them), and each sensor must be a finite number or empty. A `-999` sentinel or a value outside `VALID_RANGES` is rejected. Rejected rows go to the quarantine table with their source file.
3. **Clean** (`clean.py`): drops dead sensors and duplicates, parses and sorts by time, standardises `machine_status`, builds `breakdown_flag` using the look-ahead rows, trims context rows, flags outliers with an IQR fence computed on `NORMAL` rows only, and imputes gaps (interpolation up to 30 minutes, then medians).
4. **Validate output** (`schemas.py`, `MachineRecord`): each cleaned row must have a valid timestamp, a known status, a 0/1 target and 51 finite sensor values.
5. **Features** (`features.py`): z-scores against normal operation, mean and maximum absolute deviation, counts of sensors beyond 3 standard deviations, and 60-minute rolling statistics.
6. **Load** (`load.py`): writes `data/processed/clean_features.csv` and the SQLite table `pump_sensor_data`.

The final table has **220,320 rows × 111 columns**.

### Pydantic contracts

| Model | Checked | Example rule that rejects a row |
|---|---|---|
| `RawRecord` | Input from the API, before cleaning | `sensor_04: sentinel value -999 is not a real sensor reading` |
| `RawRecord` | Input from the API, before cleaning | `machine_status: unknown machine_status 'BOGUS'` |
| `RawRecord` | Input from the API, before cleaning | `timestamp: Input should be a valid datetime` |
| `MachineRecord` | Cleaned output, before saving | `breakdown_flag: Input should be less than or equal to 1` |

### Demo noise ("Simulate dirty data")

The sidebar toggle corrupts a **copy** of the data (dropouts, spikes, `-999` codes, messy status text, duplicate rows) so the before / after plots and the quarantine table have something to show. Corruption touches `NORMAL` rows only, so the 7 breakdowns and the recovery phases stay untouched. The screenshots below were taken with the toggle off.

## Exploratory Data Analysis: Findings

The EDA is run before and after cleaning (`eda.py`, plots in `outputs/plots/` and on the Before vs After page).

1. **Class imbalance.** Only 7 of 220,320 records are `BROKEN`. With the 24-hour early-warning target, 10,087 records (4.58 %) fall inside a failure window. Accuracy would be misleading here, so the model is judged by PR-AUC. *Plot: `class_balance.png`.*
2. **Dead and sparse sensors.** `sensor_15` is empty in every row and is dropped. `sensor_50` is missing roughly a third of its values, and the cleaning step fills them by interpolation and medians. *Plot: `missing_before.png`.*
3. **Outliers are concentrated in failure periods.** Using the IQR fence on normal operation only, 306,354 values are replaced across the file. Because the fence ignores `BROKEN` and `RECOVERING` rows, the extreme readings that come with a failure are kept. *Plot: `box_before.png`, `box_after.png`.*
4. **Correlated sensors.** *[Write the strongest sensor pair you found in your correlation plot, its coefficient, and what it means for the model. Only keep a finding you can point to on the plot.]* *Plot: `correlation_after.png`.*

*Question answered live with pandas:* "How many records fall inside a failure window in each month?" → `final.groupby(final["timestamp"].dt.to_period("M"))[TARGET].sum()`.

## Dashboard Pages

| Page | What it shows |
|---|---|
| **Dashboard** | KPI cards; sensor telemetry with rolling mean (latest samples, or ± N hours around any breakdown); failure-window records by status / month / week / weekday / hour; raw-vs-validated stream; correlation of the sensors most linked to failure |
| **Before vs After** | Missing values, distributions, boxplots, single-sensor comparison, sensor stream, summary table, plus counts of removed rows, duplicates, outliers and imputed values |
| **Risk Inference** | Choose a historical reading (healthy baseline or 2 h before a failure), adjust the 12 most relevant sensors, and get a colour-coded failure probability |
| **Data & Report** | Cleaning report (table, JSON, download), engineered-data preview, CSV sample download, save to CSV / SQLite, quarantined rows with their reasons |

### Screenshots

**Dashboard**: KPI cards, live telemetry with rolling mean and failure-window breakdown.

![Dashboard](docs/screenshots/1.png)

**Signal conditioning and correlation**: raw versus validated stream, and the sensors most linked to failure.

![Signal conditioning and correlation](docs/screenshots/2.png)

**Before vs After**: missing values, distributions and boxplots.

| Missing values | Distributions |
|---|---|
| ![Missing values](docs/screenshots/3.png) | ![Distributions](docs/screenshots/4.png) |

![Boxplots](docs/screenshots/5.png)

| Single feature | Sensor stream |
|---|---|
| ![Single feature](docs/screenshots/6.png) | ![Sensor stream](docs/screenshots/7.png) |

![Summary table](docs/screenshots/8.png)

**Risk Inference**: editable sensor readings, colour-coded result and model summary.

![Risk inference](docs/screenshots/9.png)

**Data & Report**: cleaning report and engineered data preview.

![Data and report](docs/screenshots/10.png)

## Results

Figures from a run on the full Kaggle file with the default settings (`early_warning`, 24 h horizon, demo noise off).

### Data pipeline

| Metric | Value |
|---|---|
| Records in / out | 220,320 / 220,320 |
| Duplicate rows and timestamps removed | 0 |
| Quarantined rows (input and output validation) | 0 on the real file; demo noise produces quarantined rows (see the Data & Report page) |
| Active sensors | 51 (`sensor_15` dropped, empty) |
| Missing values imputed | 430,608 (0 remaining after cleaning) |
| Values replaced by the outlier fence | 306,354 |
| `BROKEN` events | 7 |
| Records inside a failure window | 10,087 (4.58 %) |
| Final table | 220,320 rows × 111 columns |

### Baseline model

| Item | Value |
|---|---|
| Training period | first 125,330 records |
| Test period | last 80,513 records, from 2018-07-07 00:11, containing 2 failure events |
| Features | 55 (51 sensors + 4 single-reading deviation features) |
| ROC-AUC | 0.63 (0.50 = coin flip) |
| PR-AUC | 0.04 (base rate in the test period: 0.04) |

**Reading the numbers honestly:** the baseline is only slightly better than chance and its PR-AUC is about the base rate. With 7 failures in the whole file and 2 in the test set, the score is a rough indication, not a performance claim. The single-reading baseline cannot see trends, which is exactly what Phase 2 addresses (see below).

## Configuration

All settings live in `src/config.py`, and the API credentials live in `.env`.

| Setting | Default | Purpose |
|---|---|---|
| `kaggle_api_base_url` (`src/settings.py`) | `https://www.kaggle.com` | Base URL of the API (change only for testing) |
| `RAW_CSV` | `data/raw/sensor.csv` | Kaggle CSV used for the one-time conversion |
| `PARQUET_DIR` | `data/raw/` | Folder containing the 25 Parquet partitions served by the API |
| `PARQUET_ROW_GROUP_ROWS` | `10000` | Rows per parquet row group (affects how little the API reads per page) |
| `PUMP_API_KEY` (`.env`) | *(you provide it)* | Protects the FastAPI service |
| `PUMP_API_BASE_URL` (`.env`) | `http://127.0.0.1:8000` | Where the pipeline finds the API |
| `API_RATE_LIMIT_PER_MINUTE` (`.env`) | `300` | Requests per minute per key before `429` |
| `TARGET_MODE` | `"early_warning"` | `"early_warning"` or `"abnormal_state"` |
| `HORIZON_MIN` | `1440` | Warning horizon in minutes (early-warning mode) |
| `DEAD_SENSORS` | `["sensor_15"]` | Sensors dropped during cleaning |
| `SENTINEL_VALUES` | `[-999.0]` | Codes rejected by the input validation |
| `VALID_RANGES` | `{}` | Optional per-sensor limits, e.g. `{"sensor_04": (0, 2000)}` (enforced in `RawRecord`) |
| `IQR_MULTIPLIER` | `8.0` | Width of the outlier fence |
| `INTERP_LIMIT_MIN` | `30` | Longest gap (minutes) that is interpolated |
| `ROLL_WINDOW` | `60` | Window for rolling features |
| `TEST_EVENT_FRACTION` | `0.3` | Share of failure events held out for testing |

> If you changed `HORIZON_MIN` or `TARGET_MODE`, click **Re-run pipeline** in the sidebar.

## Baseline Model

`src/model.py` trains a fast **HistGradientBoosting** classifier on the 51 sensors plus four single-reading deviation features, so the dashboard has a live inference engine.

- **Leakage guard:** `machine_status` is excluded; in early-warning mode the `RECOVERING` rows (days after a failure) are left out of training and testing.
- **Event-based split:** with only 7 failures, a plain "last 20 %" split could contain none. The last ~30 % of failure *events* (from the start of their warning window onward) form the test set; there is no shuffling.
- **Metrics:** ROC-AUC, PR-AUC, precision, recall and base rate, shown on the Risk Inference page. Prefer PR-AUC over accuracy for this imbalanced problem.
- **Inference:** the Risk Inference page starts from a historical reading (healthy median or 2 h before a failure), lets you edit the 12 sensors most correlated with failure, recomputes the deviation features and returns a colour-coded result (green below 15 %, amber 15–30 %, red above 30 %).

> **Limitations:** this is a single-reading baseline with no view of trends over time, and a test set with only a couple of failure events gives a rough indication rather than a guarantee. Full modelling (rolling / lag features, cross-validation by event, imbalance handling) belongs to Phase 2.

## Testing

```bash
python -m pytest -q
```

The suite runs without internet access and without the real data. The Kaggle download and the API client are tested with fake sessions, and the FastAPI service is tested with its test client.

| File | What is tested |
|---|---|
| `test_api.py` | 401 / 403 / 503 for keys; file list; a new parquet file appears without a restart; paging returns exact rows; NaN sent as null; 404; 422 for bad names, limits and offsets; 429 with `Retry-After`; 500 with a generic message |
| `test_phase1.py` | Pydantic: valid row, empty cell, sentinel, unknown status, quarantine with source file and row number; retries for 429 / 500 / 503 and network errors; no retry for 401 / 403 / 404 / 422; `Retry-After` honoured; the pipeline's API client sends the key and pages all rows; Kaggle ZIP handling; parquet pages across row groups; the converter splits by month and keeps every row; the load writes the same CSV on each run |

## Limitations and Planned Improvements

Phase 1 is a working, reproducible foundation. These are the known weak points and how Phase 2 will address them:

| Area | Current behaviour | Planned improvement |
|---|---|---|
| Imputation | Long gaps are filled with the median of the same `machine_status`, which lets the label influence sensor values | Label-independent fill (forward-fill plus a missing-indicator, or training-period median) |
| Statistics | Outlier fences, medians and the z-score baseline are computed on the whole timeline, including the test period | Fit all learned statistics on the training period only |
| Outlier fence | 306,354 values are replaced on the real file; heavy-tailed sensors may lose genuine readings | Per-sensor review and a cap on the share of values a fence may remove |
| Probability | The output is an uncalibrated model score shown as a percentage | Probability calibration and a cost-based alert threshold |
| Evaluation | One split, 2 test failures | Leave-one-event-out cross-validation |
| Validation speed | Pydantic checks every row, twice (input and output), which takes about a minute on 220k rows | Vectorised checks for the bulk data; keep Pydantic for single-record inference |
| Features | Single-reading features only | Rolling, lag and slope features; an unsupervised baseline (PCA / Isolation Forest) |

## Deployment

The **Streamlit app** can run on Streamlit Community Cloud, but it needs the FastAPI service to be reachable from the internet. The service reads your parquet files from the machine it runs on, so you have two options:

1. **Local demo (recommended for the viva):** run the API and the dashboard on your laptop. Nothing needs to be public.
2. **Public demo:** host the API on a service such as Render or Railway, make the 25 files in `data/raw/` available to that service, and set the API secret there. Then set `PUMP_API_BASE_URL` to its address in Streamlit Secrets.

For Streamlit Community Cloud, add these in **App > Settings > Secrets** (see `.streamlit/secrets.toml.example`):

```toml
PUMP_API_KEY = "the-same-key-as-the-server"
PUMP_API_BASE_URL = "https://your-api-host.example.com"
```

`app.py` copies these into the environment, so `src/settings.py` reads them the same way as a local `.env` file.

Never commit `.env`, `.streamlit/secrets.toml` or `data/`. They are git-ignored.

## Troubleshooting

| Problem | Fix |
|---|---|
| `No PUMP_API_KEY found` | Add `PUMP_API_KEY=...` to `.env` (same value the API server uses). |
| `401` from the API | The `X-API-Key` header is missing. Check that `.env` is in the project folder. |
| `403` from the API | The key does not match the server's `PUMP_API_KEY`. Use the same value in both. |
| `503` from the API | The server was started without `PUMP_API_KEY`. Set it in `.env` and restart uvicorn. |
| `network error after 4 attempts` | The API is not running. Start `uvicorn api.main:app --port 8000`, and check `PUMP_API_BASE_URL`. |
| `The API has no parquet files` | Confirm `sensor_part_01.parquet` through `sensor_part_25.parquet` are present in `data/raw/`. |
| `429 Too Many Requests` | More than `API_RATE_LIMIT_PER_MINUTE` calls in a minute. Wait; the client retries automatically. |
| Demo bad rows do not appear | Normal chronological batches exclude `demo-` files; use a separate validation demonstration for those files. |
| `ImportError` from `src.*` | Replace all files in `src/` with the current versions and delete `__pycache__`. |
| Batch repeats unexpectedly | Keep one local uvicorn process running; its in-memory batch cursor advances to the next chronological window after each request. |

## Roadmap

- [x] **Phase 1 (this repository):** API extraction, Pydantic validation with quarantine, ETL, EDA, Streamlit dashboard, baseline risk model, tests.
- [ ] **Phase 2:** scikit-learn modelling: rolling / lag features, cross-validation by failure event, class-imbalance handling, model comparison.
- [ ] **Phase 3:** deep learning with PyTorch and experiment tracking with MLflow.

---
