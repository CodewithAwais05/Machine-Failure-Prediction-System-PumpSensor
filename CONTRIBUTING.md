# Contributing to PumpSensor Phase 01

Thank you for your interest in improving PumpSensor. This repository contains the Phase 01 data-engineering workflow: API-based extraction, validation, preprocessing, feature engineering, and exploratory data analysis.

This guide describes a cautious contribution process intended to protect the existing application and data pipeline.

## Before making a change

1. Read the relevant documentation in the `docs/` directory.
2. Identify the inputs, outputs, configuration, and downstream components affected by the change.
3. Prefer small, focused changes over broad refactors.
4. Preserve existing API contracts and data schemas unless a deliberate migration is part of the task.
5. Keep experimental work on a separate Git branch.

## Local setup

Follow the installation, environment configuration, and run instructions in the root [README](README.md). Use a Python virtual environment and install dependencies from `requirements.txt`.

Keep credentials in local environment configuration. Never commit `.env`, Streamlit secrets, API keys, passwords, or other private credentials.

## Branch and pull-request workflow

1. Start from an up-to-date `main` branch.
2. Create a descriptive branch, for example `docs/improve-api-guide` or `fix/validation-message`.
3. Make one focused change at a time.
4. Review the diff and ensure unrelated files are not included.
5. Run checks appropriate to the change and record the actual results.
6. Open a pull request against `main`, describing the motivation, scope, validation, and any remaining limitations.

Do not merge a pull request until it has been reviewed and approved by the project owner.

## Data and pipeline safety

Be especially careful when changing:

- chronological ordering and batch selection;
- raw and processed Pydantic schemas;
- missing-value handling, quarantine behavior, and imputation;
- feature engineering and healthy-baseline calculations;
- API authentication, request limits, and response formats;
- paths and formats used by downstream project phases.

Avoid overwriting source datasets or generated outputs during routine development. Use small test fixtures where possible and inspect generated files before considering them for version control.

## Testing and validation

Run the existing test suite from the repository root:

```bash
pytest
```

For Python changes, also consider a compile check:

```bash
python -m compileall -q app.py api src tests
```

A compile check verifies Python syntax compilation; it does not confirm that the API, dashboard, or data pipeline works correctly. For behavioral changes, run relevant tests and perform a focused manual check when practical.

## Documentation standards

- Keep commands consistent with the current repository.
- State the working directory where commands should be run.
- Use relative links for files within this repository.
- Distinguish implemented behavior from suggestions or planned work.
- Do not include private data, credentials, or unsupported performance claims.
- Update relevant documentation when a user-facing workflow or configuration changes.

## Pull-request checklist

- [ ] The change is limited to the intended scope.
- [ ] No credentials or unrelated generated data are included.
- [ ] Existing interfaces and data schemas are preserved, or intentional changes are explained.
- [ ] Relevant tests or checks were run.
- [ ] Test results and any remaining limitations are reported accurately.
- [ ] The complete diff has been reviewed before requesting approval.
