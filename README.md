<div align="center">

# PumpSensor — Industrial Data Engineering & Predictive Maintenance

**Phase 01 · API-Based Data Extraction · ETL · Data Validation · EDA**

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/API-FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Pydantic](https://img.shields.io/badge/Validation-Pydantic-E92063?logo=pydantic&logoColor=white)](https://docs.pydantic.dev/)
[![Streamlit](https://img.shields.io/badge/Dashboard-Streamlit-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)

[**Open Phase-01 Dashboard**](https://machine-failure-prediction-system-pumpsensor.streamlit.app/) · [Dataset](https://www.kaggle.com/datasets/nphantawee/pump-sensor-data)

</div>

## Overview

PumpSensor is a three-phase predictive-maintenance project built around industrial pump telemetry. This repository contains **Phase 01**, the data-engineering foundation: it extracts sensor records through an authenticated FastAPI service, validates incoming data, performs time-series-aware cleaning and feature engineering, and presents exploratory analysis through a Streamlit dashboard.

The pipeline is designed to make each extraction run process a changing, contiguous chronological batch of Parquet partitions rather than repeatedly selecting arbitrary individual rows.

## Phase 01 objectives

- Retrieve raw pump telemetry through a secured API.
- Validate incoming and cleaned records with Pydantic models.
- Identify and handle missing values, invalid readings, duplicates and sensor-quality issues.
- Preserve rejected records in a quarantine output with reasons for rejection.
- Apply time-series-aware cleaning and imputation.
- Engineer healthy-baseline and sensor-deviation features.
- Compare data before and after processing through EDA.
- Produce processed data for the downstream machine-learning phases.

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

The dataset is highly imbalanced: breakdown observations are rare. This is an important consideration when interpreting visualizations and any downstream predictive model.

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

## Outputs

The pipeline produces processed data and analysis artifacts used by the dashboard and subsequent phases. The repository also includes automated tests for important behaviours such as validation, batch rotation, API responses and time-aware target logic.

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
