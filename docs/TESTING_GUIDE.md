# Phase 01 Testing Guide

Run the tests from the repository root using Python 3.11 or 3.12.

## Install development dependencies

```bash
python -m venv .venv
# Activate the environment, then run:
pip install -r requirements-dev.txt
```

## Run tests

```bash
pytest -q
```

For detailed test names, use `pytest -v`.

## Test coverage

- `test_api.py`: API authentication, endpoints, pagination, batches, and errors.
- `test_phase01.py`: extraction, validation, cleaning, features, pipeline, and loading.
- `test_phase1.py`: quarantine, HTTP retries, API extraction, Parquet reading, and loading.

## GitHub Actions

The `.github/workflows/phase01-quality.yml` workflow checks Python 3.11 and 3.12. It installs development dependencies, compiles the application and tests, then runs pytest.

If tests fail, check the error and traceback, confirm dependencies are installed, and run commands from the repository root.
