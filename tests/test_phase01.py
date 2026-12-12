from __future__ import annotations

import io
import sqlite3

import numpy as np
import pandas as pd
import pytest

from src.clean import build_target, clean_data
from src.config import ALL_SENSOR_COLS, DEAD_SENSORS, SENSOR_COLS, STATUS_COL, TARGET, TIME_COL
from src.extract import extract_csv, extract_frame
from src.features import engineer_features
from src.load import load_to_db, run_query
from src.pipeline import run_pipeline
from src.schemas import validate_dataframe, validate_raw_dataframe


def make_raw_frame(rows: int = 12) -> pd.DataFrame:
    """Small deterministic dataset using the same schema as sensor.csv."""
    timestamps = pd.date_range("2018-04-01", periods=rows, freq="min")
    data: dict[str, object] = {TIME_COL: timestamps}
    for index, column in enumerate(ALL_SENSOR_COLS):
        data[column] = np.linspace(10 + index, 20 + index, rows)
    statuses = ["NORMAL"] * rows
    if rows >= 8:
        statuses[6] = "BROKEN"
        statuses[7] = "RECOVERING"
    data[STATUS_COL] = statuses
    data["Unnamed: 0"] = np.arange(rows)
    return pd.DataFrame(data)


def test_extract_normalizes_columns_and_drops_index() -> None:
    raw = make_raw_frame()
    raw.columns = [f" {column} " for column in raw.columns]
    extracted = extract_frame(raw)
    assert "Unnamed: 0" not in extracted.columns
    assert TIME_COL in extracted.columns
    assert all(column in extracted.columns for column in ALL_SENSOR_COLS)


def test_extract_rejects_empty_and_missing_schema() -> None:
    with pytest.raises(ValueError, match="no rows"):
        extract_frame(pd.DataFrame())
    incomplete = make_raw_frame().drop(columns=["sensor_00"])
    with pytest.raises(ValueError, match="missing"):
        extract_frame(incomplete)


def test_extract_rejects_duplicate_column_names() -> None:
    raw = make_raw_frame()
    raw["timestamp_copy"] = raw[TIME_COL]
    raw.columns = [TIME_COL if column == "timestamp_copy" else column for column in raw.columns]
    with pytest.raises(ValueError, match="duplicate column"):
        extract_frame(raw)


def test_extract_csv_uses_same_raw_validation() -> None:
    raw = make_raw_frame().drop(columns=["Unnamed: 0"])
    csv_buffer = io.StringIO(raw.to_csv(index=False))
    extracted = extract_csv(csv_buffer)
    assert len(extracted) == len(raw)
    assert list(extracted.columns) == list(raw.columns)


def test_pydantic_raw_validation_quarantines_invalid_record() -> None:
    raw = make_raw_frame()
    raw.loc[0, "sensor_00"] = -999.0
    valid, rejected = validate_raw_dataframe(raw)
    assert len(valid) == len(raw) - 1
    assert rejected.attrs["total_rejected"] == 1
    assert "sensor_00" in rejected.iloc[0]["reason"]
    assert "sentinel" in rejected.iloc[0]["reason"]


def test_early_warning_target_flags_rows_inside_horizon() -> None:
    raw = make_raw_frame(rows=8)
    raw[STATUS_COL] = ["NORMAL"] * 8
    raw.loc[6, STATUS_COL] = "BROKEN"
    target = build_target(raw)
    assert target.iloc[6] == 1
    assert target.iloc[5] == 1
    assert target.iloc[0] == 1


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


def test_pipeline_accepts_csv_source_and_runs_etl(tmp_path) -> None:
    raw = make_raw_frame(rows=12).drop(columns=["Unnamed: 0"])
    source = tmp_path / "sensor_input.csv"
    raw.to_csv(source, index=False)
    result = run_pipeline(source=source, save=False, make_figs=False)
    assert len(result["raw"]) == len(raw)
    assert len(result["clean"]) > 0
    assert TARGET in result["final"].columns
    assert "rows_in" in result["report"]
    assert "rows_out" in result["report"]


def test_load_overwrites_csv_and_sqlite_without_duplicate_rows(tmp_path, monkeypatch) -> None:
    import src.load as load_module

    csv_path = tmp_path / "processed" / "features.csv"
    db_path = tmp_path / "maintenance.db"
    monkeypatch.setattr(load_module, "PROCESSED_CSV", csv_path)
    monkeypatch.setattr(load_module, "DB_PATH", db_path)
    # Normal extraction removes the source CSV's legacy index column before loading.
    raw = make_raw_frame().drop(columns=["Unnamed: 0"])
    cleaned, _ = clean_data(raw)
    valid, _ = validate_dataframe(cleaned)
    featured, _ = engineer_features(valid)

    load_to_db(featured)
    load_to_db(featured)

    assert csv_path.exists()
    assert db_path.exists()
    loaded = pd.read_csv(csv_path)
    assert len(loaded) == len(featured)
    assert "Unnamed: 0" not in loaded.columns
    with sqlite3.connect(db_path) as connection:
        count = pd.read_sql_query("SELECT COUNT(*) AS n FROM pump_sensor_data", connection)
    assert int(count.loc[0, "n"]) == len(featured)

    with pytest.raises(ValueError, match="Only SELECT"):
        run_query("DELETE FROM pump_sensor_data")
