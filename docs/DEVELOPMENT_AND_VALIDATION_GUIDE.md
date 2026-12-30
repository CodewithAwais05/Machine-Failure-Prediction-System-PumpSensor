# Phase 01 Development and Validation Guide

This guide provides a practical reference for running and checking the Phase 01 PumpSensor project. It complements the root [README](../README.md) and the component-specific guides in this directory.

## 1. Understand the main workflow

Phase 01 prepares sensor data for the later machine-learning phases. At a high level, the workflow is:

1. Retrieve sensor records through the configured API.
2. Validate incoming records.
3. identify invalid or problematic records and retain rejection details where applicable.
4. Clean and preprocess the chronological sensor data.
5. Create engineered features.
6. Validate and save processed data.
7. Inspect data quality and exploratory analysis in the dashboard.

Use the [architecture guide](ARCHITECTURE.md), [API guide](API_GUIDE.md), and [data workflow guide](DATA_WORKFLOW.md) for implementation details.

## 2. Start the services locally

Use the commands in the root README and run services from the repository root.

Start the API:

```bash
uvicorn api.main:app --host 127.0.0.1 --port 8000
```

In a separate terminal, start the Streamlit dashboard:

```bash
streamlit run app.py
```

The API's interactive documentation is available at:

```text
http://127.0.0.1:8000/docs
```

The health endpoint can be used to check whether the API is responding:

```text
http://127.0.0.1:8000/health
```

Protected API routes require the configured API key. Keep the server and client configuration aligned, and do not place real credentials in source files.

## 3. Run automated tests

From the repository root, run:

```bash
pytest
```

Review the test summary and investigate failures before treating a change as validated. For Python source changes, a compile check can also help catch syntax errors:

```bash
python -m compileall -q app.py api src tests
```

The compile check does not execute application workflows or verify API connectivity, data correctness, or dashboard behavior.

## 4. Validate changes by area

| Change area | Checks to consider |
|---|---|
| API routes or authentication | Health check, protected-route authentication, request validation, and response shape |
| Data extraction | File selection, pagination, chronological order, and handling of unavailable files |
| Pydantic schemas | Valid records, invalid records, missing fields, and rejection details |
| Cleaning and preprocessing | Missing values, duplicates, sensor-quality cases, and chronological behavior |
| Feature engineering | Expected feature names, finite values, baseline behavior, and output schema |
| Streamlit dashboard | Application startup, API connection, and the affected page or interaction |
| Documentation | Relative links, command accuracy, headings, and consistency with the implementation |

This table is a validation checklist, not a statement that every check is currently automated.

## 5. Protect data and generated outputs

- Do not edit the original dataset merely to test a code change.
- Prefer small, controlled test inputs and temporary output locations.
- Preserve timestamp ordering when working with time-series data.
- Inspect generated files before adding them to a commit.
- Do not commit secrets, local environment files, or large generated artifacts unless the project explicitly requires them.

## 6. Troubleshooting checklist

### API does not start

- Confirm that the virtual environment is active.
- Install dependencies from `requirements.txt`.
- Run the command from the repository root.
- Check whether port 8000 is already in use.

### Dashboard cannot reach the API

- Confirm that the API process is running.
- Check that the configured API base URL uses the correct host and port.
- Verify that the client and server use the same API key.
- For a hosted dashboard, ensure the API is reachable from the hosted environment; a local loopback address is not reachable from an external server.

### Tests fail

- Read the first relevant traceback and identify the failing test.
- Check whether the failure is caused by the change, environment configuration, or test data.
- Avoid weakening or deleting a test simply to obtain a passing result.
- Report unresolved failures clearly in the pull request.

## 7. Record validation accurately

When submitting a change, report:

1. What changed and why.
2. Which files were affected.
3. Which commands or manual checks were run.
4. The actual result of each check.
5. Any checks that were not run and any known limitations.

This makes project changes easier to review and helps preserve confidence in the pipeline.
