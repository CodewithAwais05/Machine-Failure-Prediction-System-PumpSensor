# Phase 01 Data Quality and Validation

This document describes the input checks, cleaning rules, rejected-row handling, and final output checks implemented in `src/schemas.py`, `src/clean.py`, and `src/pipeline.py`.

## 1. Required input structure

The cleaning step requires a timestamp, machine status, and the configured sensor columns. The project configuration defines 52 source sensor columns (`sensor_00` through `sensor_51`); `sensor_15` is configured as a dead sensor because it is entirely empty in the source dataset and is dropped during cleaning.

Accepted machine statuses are:

- `NORMAL`
- `BROKEN`
- `RECOVERING`

## 2. Raw-record validation

Before cleaning, `validate_raw_dataframe` checks each extracted row against the `RawRecord` Pydantic contract:

- Timestamp must be a valid date/time value.
- Machine status must be one of the configured valid statuses (comparison is case-insensitive after trimming).
- Sensor values must be finite numbers or empty.
- The configured sentinel value `-999` is not accepted as a real sensor reading.
- Configured per-sensor valid ranges are enforced when present. The current `VALID_RANGES` configuration is empty, so no additional physical range limits are active by default.

Empty sensor cells are allowed at this stage because the cleaning process is responsible for imputing them.

Rows that fail raw validation are excluded from the valid input frame and recorded in the rejection output.

## 3. Cleaning rules

The `clean_data` function applies the following operations:

1. Trims whitespace from column names and checks that all required columns exist.
2. Drops configured dead sensors.
3. Removes exact duplicate rows.
4. Parses timestamps, removes rows with invalid or missing timestamps, sorts chronologically, and keeps the first row for duplicate timestamps.
5. Normalizes machine status by trimming whitespace and converting it to uppercase; rows with missing or unsupported statuses are removed.
6. Builds the `breakdown_flag` target using the configured target mode. The current configuration uses `early_warning`: a row is positive when a BROKEN event occurs within the next 1,440 minutes (24 hours).
7. Converts sensor columns to numeric values. Unparseable values become missing values.
8. Replaces sentinel values and non-finite readings with missing values. Configured range violations are also treated as missing values.
9. Detects outliers using an IQR fence calculated from NORMAL rows only. The fence is applied only to NORMAL rows; extreme readings in BROKEN and RECOVERING states are retained.
10. Fills sensor gaps using time-based linear interpolation for gaps up to the configured 30-minute limit, then the median for the same machine status, and finally the global sensor median.

The function returns both the cleaned dataframe and a report containing row counts and cleaning statistics.

## 4. Validation after cleaning

After cleaning, `validate_dataframe` checks the output against the `MachineRecord` contract:

- Timestamp must be valid.
- Machine status must match one of the configured statuses.
- `breakdown_flag` must be an integer equal to 0 or 1.
- Every configured sensor value must be present and finite.

Rows that fail this second contract are excluded from the valid cleaned dataframe and included in the rejection records.

## 5. Rejected-row records

The validation engine records the validation stage, source file (when available), row index, and validation reason. Detailed rejection reporting is capped at 1,000 rows by default to limit report size; the dataframe metadata retains the true total rejected count.

The pipeline combines raw-input and post-cleaning rejection frames and adds the total counts to the cleaning report. This makes rejected data visible rather than silently treating it as valid output.

## 6. Review points

When reviewing a pipeline run, check:

- The input and output row counts in the cleaning report.
- Counts of invalid dates, invalid statuses, duplicates, impossible values, and replaced outliers.
- Missing-value counts before and after imputation.
- The number of rows rejected at raw input and after cleaning.
- The target mode and target distribution.

## Implementation references

- `src/config.py` — required columns, statuses, sentinel values, target settings, and cleaning thresholds.
- `src/schemas.py` — raw and cleaned Pydantic contracts and quarantine logic.
- `src/clean.py` — cleaning operations and cleaning report.
- `src/pipeline.py` — ordering of validation, cleaning, rejection aggregation, and feature engineering.

This guide documents the current configured behaviour. It does not change validation rules, cleaning logic, model inputs, datasets, or application behaviour.
