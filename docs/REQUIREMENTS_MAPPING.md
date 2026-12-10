# Phase 01: where each requirement is met

| Requirement (course spec / viva checklist) | Where it is implemented | Checked by |
|---|---|---|
| Build an ETL pipeline that extracts from an API | `src/extract.py` (`load_from_api`), `api/main.py` | `tests/test_phase1.py::test_load_from_api_*` |
| API key stored in `.env`, read with pydantic-settings | `src/settings.py`, `.env.example` | `test_load_from_api_without_key_gives_helpful_error` |
| Endpoint, query parameters and status codes explained | `api/main.py` (module docstring, README "The FastAPI service") | `tests/test_api.py` |
| 401 / 403 / 404 / 422 / 429 / 500 handled | `api/main.py`, `src/http_client.py` | `tests/test_api.py`, `tests/test_phase1.py` |
| Retry on 429 and 5xx with Retry-After | `src/http_client.py` (`get_with_retries`) | `test_429_then_500_then_200_succeeds`, `test_retry_after_header_is_honoured` |
| Data can change; new files appear without restart | `src/parquet_store.py` (reads on every call) | `test_new_file_appears_without_restart` |
| Data split into several parquet files | `src/convert_to_parquet.py` (run once on `sensor.csv`) | `test_convert_splits_by_month_and_keeps_every_row` |
| Transform with pandas (cleaning steps, row counts) | `src/clean.py`, `src/pipeline.py` (report) | pipeline report: `rows_in`, `rows_out` |
| Validate with Pydantic, show a rejected record | `src/schemas.py` (`RawRecord`, `MachineRecord`, quarantine), `scripts/make_demo_bad_rows.py` | `test_quarantine_keeps_row_number_source_and_reason` |
| Output saved to CSV and database | `src/load.py` (`to_csv(index=False)`, `to_sql(if_exists="replace")`) | `test_rerun_overwrites_csv_without_index_or_duplicates` |
| Structured EDA with plots and findings | `src/eda.py`, README "Exploratory Data Analysis: Findings" | plots in `outputs/plots/` |
| Runs on the student's laptop from a fresh terminal | README "Quick Start" | run the steps on a clean machine |
| Student's own commits on GitHub | repository history | GitHub commits page |
| Group roles | README "Team" table | fill in member names |
