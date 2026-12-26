# Phase 01 Testing Guide

This guide explains how to run the automated tests and what the current test modules cover. It is based on the repository's `tests/` directory, `requirements-dev.txt`, and `.github/workflows/phase01-quality.yml`.

## 1. Set up the development environment

Use Python 3.11 or 3.12, matching the versions configured in the GitHub Actions workflow.

Create and activate a virtual environment, then install the development dependencies from the repository root:

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

macOS / Linux:

```bash
source .venv/bin/activate
```

Install the development requirements:

```bash
python -m pip install --upgrade pip
pip install -r requirements-dev.txt
```

The development requirements include the main project requirements, pytest, and HTTPX for API testing.

## 2. Run the complete test suite

From the repository root, run:

```bash
pytest -q
```

To see more detailed test names and results, run:

```bash
pytest -v
```

Pytest discovers the test modules in `tests/`. A successful run ends with a summary showing the number of passed tests. If a test fails, review the reported test name, assertion, and traceback before changing project code.

## 3. Test module coverage

### `tests/test_api.py`

Covers the FastAPI service, including:

- Public health-check behaviour and API-key authentication responses.
- Listing Parquet files and detecting newly added files.
- Chronological batch rotation and look-ahead partition selection.
- Paginated record retrieval, empty pages, and unknown-file responses.
- Invalid request parameters and JSON handling of missing numeric values.
- Rate limiting and generic handling of unexpected server errors.

### `tests/test_phase01.py`

Covers the main data pipeline, including:

- CSV/frame extraction, column normalization, and input-schema checks.
- Raw and cleaned Pydantic validation and rejected-row reporting.
- Early-warning target creation and cleaning behaviour.
- Feature engineering and finite deviation features.
- Running the ETL pipeline with a CSV source.
- CSV/SQLite loading and read-query restrictions.

### `tests/test_phase1.py`

Covers additional validation and API-client behaviour, including:

- Raw-record acceptance and rejection cases.
- Quarantine metadata and look-ahead context handling.
- HTTP retries, retry-after handling, and client/server error responses.
- API-key handling and paginated API extraction.
- Parquet page reads across row groups.
- Repeated CSV/SQLite loads without duplicate rows.

## 4. GitHub Actions quality workflow

The workflow `.github/workflows/phase01-quality.yml` runs on pushes to `main` and `phase01-completion-quality`, and on pull requests targeting `main`.

It runs the checks on Python 3.11 and 3.12. For each version it:

1. Checks out the repository.
2. Sets up Python and pip caching.
3. Installs `requirements-dev.txt`.
4. Compiles `app.py`, `src`, and `tests` using `compileall`.
5. Runs `pytest -q`.

Check the Actions tab on GitHub for the status and logs of a workflow run.

## 5. Troubleshooting

- **Missing package:** Confirm the virtual environment is active and reinstall with `pip install -r requirements-dev.txt`.
- **Wrong Python version:** Use Python 3.11 or 3.12 to match the CI matrix.
- **Import errors:** Run pytest from the repository root; `tests/conftest.py` also adds the project root to the import path.
- **API test failures:** Review the failing assertion and the test's temporary API/data fixtures. The API tests use a FastAPI test client and temporary Parquet files.
- **Compilation failures in CI:** Read the compile step output and check the indicated Python file and line before making a fix.

## Implementation references

- `requirements-dev.txt` — development and test dependencies.
- `tests/test_api.py` — API tests.
- `tests/test_phase01.py` — extraction, cleaning, features, pipeline, and loading tests.
- `tests/test_phase1.py` — validation, HTTP client, API extraction, Parquet, and loading tests.
- `.github/workflows/phase01-quality.yml` — automated quality workflow.

This document describes the existing test setup. It does not add tests, alter CI configuration, or change application code.
