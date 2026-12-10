from __future__ import annotations

import io
import sqlite3

import numpy as np
import pandas as pd
import pytest

from src.clean import build_target, clean_data
from src.config import ALL_SENSOR_COLS, DEAD_SENSORS, HORIZON_MIN, SENSOR_COLS, STATUS_COL, TARGET, TIME_COL
from src.extract import extract_csv, validate_raw_frame
from src.features import engineer_features
from src.load import load_to_db, run_query
from src.pipeline import run_pipeline
from src.schemas import validate_dataframe


def make_raw_frame(rows: int = 12) -> pd.DataFrame:
    """Small deterministic dataset using the same schema as sensor.csv."""
    timestamps = pd.date_range("2018-04-01", periods=rows, freq="min")
    data: dict[str, object] = {TIME_COL: timestamps}
    for index, column in enumerate(ALL_SENSOR_COLS):
        # Give each sensor a non-constant signal while keeping values realistic.
        data[column] = np.linspace(10 + index, 20 + index, rows)
    statuses = ["NORMAL"] * rows
    if rows >= 8:
        statuses[6] = "BROKEN"
        statuses[7] = "RECOVERING"
    data[STATUS_COL] = statuses
    data["Unnamed: 0"] = np.arange(rows)
    return pd.DataFrame(data)


def test_raw_validation_normalizes_columns_and_drops_index() -> None:
    raw = make_raw_frame()
    raw.columns = [f" {column} " for column in raw.columns]

    extracted = validate_raw_frame(raw)

    assert "Unnamed: 0" not in extracted.columns
    assert TIME_COL in extracted.columns
    assert all(column in extracted.columns for column in ALL_SENSOR_COLS)


def test_raw_validation_rejects_empty_and_missing_schema() -> None:
    with pytest.raises(ValueError, match="empty"):
        validate_raw_frame(pd.DataFrame())

    incomplete = make_raw_frame().drop(columns=["sensor_00"])
    with pytest.raises(ValueError, match="missing"):
        validate_raw_frame(incomplete)


def test_raw_validation_rejects_duplicate_column_names() -> None:
    raw = make_raw_frame()
    raw["timestamp_copy"] = raw[TIME_COL]
    raw.columns = [TIME_COL if column == "timestamp_copy" else column for column in raw.columns]

    with pytest.raises(ValueError, match="duplicate column"):
        validate_raw_frame(raw)


def test_extract_csv_uses_same_raw_validation() -> None:
    raw = make_raw_frame().drop(columns=["Unnamed: 0"])
    csv_buffer = io.StringIO(raw.to_csv(index=False))

    extracted = extract_csv(csv_buffer)

    assert len(extracted) == len(raw)
    assert list(extracted.columns) == list(raw.columns)


def test_early_warning_target_flags_rows_inside_horizon() -> None:
    raw = make_raw_frame(rows=8)
    raw[STATUS_COL] = ["NORMAL"] * 8
    raw.loc[6, STATUS_COL] = "BROKEN"

    target = build_target(raw)

    assert target.iloc[6] == 1  # the BROKEN row itself is included
    assert target.iloc[5] == 1
    assert target.iloc[0] == 1  # 6 minutes is inside the configured 24-hour horizon


def test_cleaning_drops_dead_sensor_and_removes_missing_values() -> None:
    raw = make_raw_frame()
    raw["sensor_00"] = raw["sensor_00"].astype(float)
    raw.loc[2, "sensor_00"] = np.nan
    raw.loc[3, "sensor_01"] = -999.0

    cleaned, report = clean_data(raw)

    assert all(column not in cleaned.columns for column in DEAD_SENSORS)
    assert cleaned[SENSOR_COLS].isna().sum().sum() == 0
    assert cleaned[TARGET].isin([0, 1]).all()
    assert report["missing_after_cleaning"] == 0


def test_schema_validation_quarantines_invalid_rows() -> None:
    raw = make_raw_frame()
    cleaned, _ = clean_data(raw)
    cleaned.loc[0, SENSOR_COLS[0]] = np.inf

    valid, rejected = validate_dataframe(cleaned)

    assert len(valid) == len(cleaned) - 1
    assert rejected.attrs["total_rejected"] == 1
    assert len(rejected) == 1
    assert "sensor_" in rejected.iloc[0]["reason"]


def test_feature_engineering_returns_finite_deviation_features() -> None:
    cleaned, _ = clean_data(make_raw_frame())
    valid, rejected = validate_dataframe(cleaned)
    assert rejected.empty

    featured, stats = engineer_features(valid)

    expected = {
        "deviation_mean_abs",
        "deviation_max_abs",
        "n_sensors_beyond_3sd",
        "n_zero_sensors",
        "deviation_roll_mean",
        "deviation_roll_std",
    }
    assert expected.issubset(featured.columns)
    assert np.isfinite(featured[list(expected)].to_numpy()).all()
    assert set(stats) == set(SENSOR_COLS)


def test_pipeline_accepts_dataframe_and_trims_lookahead_rows() -> None:
    raw = make_raw_frame(rows=12)
    cutoff = raw[TIME_COL].iloc[4]

    result = run_pipeline(
        raw_df=raw,
        trim_after=cutoff,
        save=False,
        make_figs=False,
    )

    assert len(result["raw"]) == 5
    assert len(result["clean"]) == 5
    assert len(result["final"]) == 5
    # The later failure is visible to target construction through look-ahead context.
    assert result["final"].loc[0, TARGET] == 1
    assert result["report"]["context_rows_trimmed"] == 7


def test_pipeline_rejects_trim_window_with_no_rows() -> None:
    raw = make_raw_frame(rows=8)

    with pytest.raises(ValueError, match="does not include any rows"):
        run_pipeline(
            raw_df=raw,
            trim_after="2017-01-01",
            save=False,
            make_figs=False,
        )


def test_load_writes_csv_and_sqlite_and_query_is_read_only(tmp_path, monkeypatch) -> None:
    import src.load as load_module

    csv_path = tmp_path / "processed" / "features.csv"
    db_path = tmp_path / "maintenance.db"
    monkeypatch.setattr(load_module, "PROCESSED_CSV", csv_path)
    monkeypatch.setattr(load_module, "DB_PATH", db_path)

    cleaned, _ = clean_data(make_raw_frame())
    valid, _ = validate_dataframe(cleaned)
    featured, _ = engineer_features(valid)

    load_to_db(featured)

    assert csv_path.exists()
    assert db_path.exists()
    loaded = pd.read_csv(csv_path)
    assert len(loaded) == len(featured)

    # run_query uses module constants, so point them at the temporary database.
    result = pd.read_sql_query("SELECT COUNT(*) AS n FROM pump_sensor_data", sqlite3.connect(db_path))
    assert int(result.loc[0, "n"]) == len(featured)

    monkeypatch.setattr(load_module, "DB_PATH", db_path)
    with pytest.raises(ValueError, match="Only SELECT"):
        run_query("DELETE FROM pump_sensor_data")
