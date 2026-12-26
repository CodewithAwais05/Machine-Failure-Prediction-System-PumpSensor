<div align="center">

# PumpSensor — Industrial Data Engineering & Predictive Maintenance

**Phase 01 · API-Based Data Extraction · ETL · Data Validation · EDA**

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/API-FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Pydantic](https://img.shields.io/badge/Validation-Pydantic-E92063?logo=pydantic&logoColor=white)](https://docs.pydantic.dev/)
[![Streamlit](https://img.shields.io/badge/Dashboard-Streamlit-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)

[**Open Phase-01 Dashboard**](https://machine-failure-prediction-system-pumpsensor.streamlit.app/) · [Dataset](https://www.kaggle.com/datasets/nphantawee/pump-sensor-data)

</div>

## Table of contents

- [Overview](#overview)
- [Phase 01 objectives](#phase-01-objectives)
- [Dataset](#dataset)
- [Architecture and data flow](#architecture-and-data-flow)
- [Key components](#key-components)
- [Technology stack](#technology-stack)
- [Getting started](#getting-started)
- [Outputs](#outputs)
- [Frontend screenshots](#frontend-screenshots)
- [Frontend screenshots](#frontend-screenshots)
- [Frontend screenshots](#frontend-screenshots)
- [Frontend screenshots](#frontend-screenshots)
- [Frontend screenshots](#frontend-screenshots)
- [Frontend screenshots](#frontend-screenshots)
- [Frontend screenshots](#frontend-screenshots)
- [Frontend screenshots](#frontend-screenshots)
- [Frontend screenshots](#frontend-screenshots)
- [Frontend screenshots](#frontend-screenshots)
- [Frontend screenshots](#frontend-screenshots)
- [Frontend screenshots](#frontend-screenshots)
- [Frontend screenshots](#frontend-screenshots)
- [Three-phase project roadmap](#three-phase-project-roadmap)
- [Important considerations](#important-considerations)
- [Troubleshooting and common setup issues](#troubleshooting-and-common-setup-issues)
- [Author and academic context](#author-and-academic-context)

## Overview

PumpSensor is a three-phase predictive-maintenance project built around industrial pump telemetry. This repository covers **Phase 01: data engineering and exploratory data analysis**. It retrieves sensor records through an authenticated FastAPI service, validates incoming data, applies time-series-aware cleaning and feature engineering, and presents data-quality checks and exploratory analysis through a Streamlit dashboard.

Each extraction run is designed to process a changing, contiguous chronological batch of Parquet partitions. This keeps the data retrieval workflow aligned with the time order of the sensor readings.

## Phase 01 objectives

- Retrieve pump sensor telemetry through the authenticated API.
- Validate raw and processed records using Pydantic schemas.
- Identify missing values, invalid readings, duplicate records and sensor-quality issues.
- Retain rejected records in a quarantine output with rejection details.
- Apply cleaning and imputation methods that account for time-series ordering.
- Create healthy-baseline and sensor-deviation features.
- Explore data quality, sensor behaviour and machine status before and after processing.
- Prepare processed sensor data for the downstream machine-learning phases.

## Dataset

The project uses the [Pump Sensor Data dataset on Kaggle](https://www.kaggle.com/datasets/nphantawee/pump-sensor-data).

| Property | Description |
|---|---|
| Source file | `sensor.csv` |
| Approximate size | 220,320 observations |
| Sensor channels | `sensor_00` through `sensor_51` |
| Additional fields | Timestamp and machine status |
| Status labels | `NORMAL`, `RECOVERING`, `BROKEN` |
| Sampling | Approximately one reading per minute |
| Data challenges | Missing readings, an entirely empty sensor channel, and rare breakdown observations |

The dataset is highly imbalanced because breakdown observations are rare. Keep this limitation in mind when interpreting exploratory visualizations and evaluating predictive models in the later project phases.

## Architecture and data flow

```text
Kaggle Pump Sensor Dataset
          |
          v
Raw CSV -> Chronological Parquet partitions
          |
          v
Authenticated FastAPI service
          |
          v
Batch extraction + paginated record retrieval
          |
          v
Pydantic input validation
          |
          v
Cleaning -> quarantine -> imputation
          |
          v
Feature engineering
          |
          v
Pydantic output validation
          |
          v
Processed data + EDA + Streamlit dashboard
          |
          v
Phase-02 machine-learning workflow
```

## Key components

### 1. API-based extraction

The FastAPI service exposes health, file-listing, batch-selection and paginated-record endpoints. Protected endpoints use the `X-API-Key` request header. The batch endpoint selects the next chronological window of Parquet partitions.

Start the API from the repository root:

```bash
uvicorn api.main:app --host 127.0.0.1 --port 8000
```

Interactive API documentation is available at `http://127.0.0.1:8000/docs`.

### Verify the API

After starting FastAPI, open `http://127.0.0.1:8000/health` in your browser. A running service returns:

```json
{"status": "ok"}
```

You can also open `http://127.0.0.1:8000/docs` to inspect the available endpoints and their request parameters. The health endpoint is public; the protected `/v1` endpoints require the configured API key.


### 2. Data validation

Pydantic schemas validate raw records before cleaning and processed records before they are saved. Invalid records are captured with diagnostic information rather than being silently discarded.

### 3. Data cleaning and preprocessing

The pipeline includes sensor-quality checks, empty/dead-sensor handling, duplicate detection, status-aware outlier treatment and time-series gap handling. Cleaning decisions are designed around chronological sensor data rather than treating every row as an unrelated observation.

### 4. Feature engineering

Healthy-operation baselines are used to derive sensor-level standardized values and deviation-related features. These features help describe how current measurements differ from normal operating behaviour.

### 5. Exploratory data analysis

The dashboard supports before-and-after inspection of data quality, sensor distributions, missingness, machine status and engineered features.

## Technology stack

| Area | Tools |
|---|---|
| Language | Python |
| Data processing | Pandas, NumPy |
| Parquet | PyArrow |
| API | FastAPI, Uvicorn |
| Validation and configuration | Pydantic, pydantic-settings |
| HTTP communication | Requests |
| Visualization | Matplotlib |
| Dashboard | Streamlit |
| Testing | Pytest |

## Getting started

### Requirements

- Python 3.11 or newer
- Git
- Access to the configured API and its Parquet data source

### Installation

```bash
git clone https://github.com/CodewithAwais05/Machine-Failure-Prediction-System-PumpSensor.git
cd Machine-Failure-Prediction-System-PumpSensor

python -m venv .venv
```

Activate the environment:

**Windows**
```powershell
.venv\Scripts\Activate.ps1
```

**macOS / Linux**
```bash
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

### Configure environment variables

Copy the example environment file and set your own API key and API URL:

```bash
# Windows
copy .env.example .env

# macOS / Linux
cp .env.example .env
```

Set these values in `.env`:

```env
PUMP_API_KEY=replace_with_your_own_secret
PUMP_API_BASE_URL=http://127.0.0.1:8000
```

Never commit real API keys, passwords or other secrets to GitHub. For Streamlit Community Cloud, configure the required values in the app's Secrets settings. The API must be reachable from the deployed application.

### Run locally

Start the API in one terminal:

```bash
uvicorn api.main:app --host 127.0.0.1 --port 8000
```

Start the dashboard in another terminal:

```bash
streamlit run app.py
```

## Running tests

Run the automated test suite from the repository root after installing the project dependencies:

```bash
pytest
```

Pytest will discover and run the available test files. Review the terminal summary to check whether the tests passed or failed.

## Troubleshooting and common setup issues

### API does not start

- Run the command from the repository root so Python can import the `api` and `src` packages.
- Confirm that the virtual environment is activated and that dependencies are installed with `pip install -r requirements.txt`.
- If port 8000 is already in use, stop the process using it or choose another port. If you choose another port, update `PUMP_API_BASE_URL` to match.

### API authentication errors

The protected `/v1` endpoints require the `X-API-Key` header. Check the following responses:

| Status | Meaning | What to check |
|---|---|---|
| `401` | API key header is missing | Confirm the client is sending `X-API-Key`. |
| `403` | API key is incorrect | Make sure the client's `PUMP_API_KEY` matches the API server's key. |
| `503` | API server has no key configured | Set `PUMP_API_KEY` in the server environment. |
| `429` | Request rate limit reached | Wait for the period indicated by the `Retry-After` response header before retrying. |

The `/health` endpoint does not require an API key and can be used to check whether the service is responding.

### Dashboard cannot connect to the API

- Confirm that the FastAPI service is running and that `PUMP_API_BASE_URL` points to the correct address.
- For local development, use `http://127.0.0.1:8000` when the API is running on the same computer.
- For Streamlit Community Cloud, configure `PUMP_API_KEY` and `PUMP_API_BASE_URL` in the app's Secrets settings. The API must be reachable from the deployed app; a localhost address on your own computer is not publicly reachable.

### Record request returns an error

- A `404` response means the requested Parquet file was not found.
- A `422` response means a request parameter is invalid. For `/v1/records`, check the file name, ensure `offset` is zero or greater, and keep `limit` between 1 and 5000.
- Check that the configured Parquet data source is available to the API service.

## Phase 01 documentation

Detailed guides for the main project components:

- [Architecture](docs/ARCHITECTURE.md)
- [Dashboard user guide](docs/DASHBOARD_GUIDE.md)
- [API guide](docs/API_GUIDE.md)
- [Data processing workflow](docs/DATA_WORKFLOW.md)
- [Data quality and validation](docs/DATA_QUALITY.md)
- [Testing guide](docs/TESTING_GUIDE.md)
- [Output files guide](docs/OUTPUT_FILES_GUIDE.md)
- [Requirements mapping](docs/REQUIREMENTS_MAPPING.md)
- [Professor viva guide](docs/PROFESSOR_VIVA_GUIDE.md)

## Outputs

The pipeline produces processed data and analysis artifacts for the dashboard and subsequent project phases. The repository also includes automated tests covering behaviours such as data validation, batch rotation, API responses and time-aware target logic.

## Frontend screenshots

The following screenshots show the Phase 01 frontend and dashboard interface.

<details>
<summary>View all 13 frontend screenshots</summary>

### Screenshot 1

![Frontend screenshot 1](frontend-screenshots/1.png)

### Screenshot 2

![Frontend screenshot 2](frontend-screenshots/2.png)

### Screenshot 3

![Frontend screenshot 3](frontend-screenshots/3.png)

### Screenshot 4

![Frontend screenshot 4](frontend-screenshots/4.png)

### Screenshot 5

![Frontend screenshot 5](frontend-screenshots/5.png)

### Screenshot 6

![Frontend screenshot 6](frontend-screenshots/6.png)

### Screenshot 7

![Frontend screenshot 7](frontend-screenshots/7.png)

### Screenshot 8

![Frontend screenshot 8](frontend-screenshots/8.png)

### Screenshot 9

![Frontend screenshot 9](frontend-screenshots/9.png)

### Screenshot 10

![Frontend screenshot 10](frontend-screenshots/10.png)

### Screenshot 11

![Frontend screenshot 11](frontend-screenshots/11.png)

### Screenshot 12

![Frontend screenshot 12](frontend-screenshots/12.png)

### Screenshot 13

![Frontend screenshot 13](frontend-screenshots/13.png)

</details>

## Three-phase project roadmap

| Phase | Focus | Main outcome |
|---|---|---|
| **01 — This repository** | ETL, validation, preprocessing and EDA | Reliable, analysis-ready sensor data |
| **02** | Scikit-learn machine learning | Trained classifiers, evaluation and failure-risk predictions |
| **03** | Advanced ML and PyTorch deep learning | Neural-network experiments and experiment tracking |

- [Phase-02 repository](https://github.com/CodewithAwais05/Machine-Failure-Prediction-System-PumpSensor-Phase02)
- [Phase-03 repository](https://github.com/CodewithAwais05/Machine-Failure-Prediction-System-PumpSensor-Phase03)

## Important considerations

- The dataset contains very few breakdown observations, so class imbalance and limited failure events affect analysis and evaluation.
- Sensor readings are time-dependent; chronological ordering should be preserved.
- A successful dashboard deployment depends on correct API reachability and secret configuration.
- This phase focuses primarily on data engineering and exploratory analysis; predictive modelling is developed further in Phases 02 and 03.

## Author and academic context

Developed as part of an Artificial Intelligence academic project by **Team NEXORA**.

**Project:** PumpSensor — Predictive Maintenance and Machine Failure Prediction System.
