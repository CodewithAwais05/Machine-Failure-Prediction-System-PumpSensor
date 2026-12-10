"""Validation (Pydantic), HTTP retries, the API client, the converter and the load step."""

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import pytest
import requests

import src.extract as extract
from src.clean import clean_data
import src.http_client as http_client
import src.load as load
import src.parquet_store as store
from src.config import ALL_SENSOR_COLS, STATUS_COL, TIME_COL, TARGET
from src.http_client import ApiError, get_with_retries
from src.schemas import RawRecord, validate_raw_dataframe
from tests.helpers import FakeResponse, FakeSession, good_row


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr(http_client.time, "sleep", lambda s: None)


@pytest.fixture
def api_key(monkeypatch):
    monkeypatch.setenv("PUMP_API_KEY", "test-key-123")
    monkeypatch.setenv("KAGGLE_API_TOKEN", "kaggle-token-456")


# ------------------------------------------------------------
# Pydantic quarantine
# ------------------------------------------------------------

def test_valid_row_accepted():
    RawRecord.model_validate(good_row())


def test_empty_sensor_cell_allowed_at_input():
    RawRecord.model_validate(good_row(sensor_04=None))


def test_sentinel_rejected_and_named():
    with pytest.raises(Exception, match="sentinel value -999"):
        RawRecord.model_validate(good_row(sensor_04=-999.0))


def test_unknown_status_rejected():
    with pytest.raises(Exception, match="unknown machine_status"):
        RawRecord.model_validate(good_row(**{STATUS_COL: "BOGUS"}))


def test_messy_known_status_accepted_then_cleaned():
    RawRecord.model_validate(good_row(**{STATUS_COL: " normal "}))


def test_quarantine_keeps_row_number_source_and_reason():
    df = pd.DataFrame([
        {**good_row(), "source_file": "2018-04.parquet"},
        {**good_row(sensor_04=-999.0), "source_file": "demo.parquet"},
        {**good_row(**{STATUS_COL: "BAD"}), "source_file": "demo.parquet"},
    ])
    valid, rejected = validate_raw_dataframe(df)
    assert len(valid) == 1
    assert list(rejected["row_index"]) == [1, 2]
    assert list(rejected["source_file"]) == ["demo.parquet", "demo.parquet"]
    assert rejected.attrs["total_rejected"] == 2




def test_lookahead_partition_labels_batch_end_without_leaking_context_rows():
    selected_1 = good_row(**{TIME_COL: "2018-04-01 00:00"})
    selected_2 = good_row(**{TIME_COL: "2018-04-01 00:01"})
    context = good_row(**{
        TIME_COL: "2018-04-02 00:00",
        STATUS_COL: "BROKEN",
    })
    for row in (selected_1, selected_2, context):
        row["sensor_15"] = None

    cleaned, report = clean_data(
        pd.DataFrame([selected_1, selected_2, context]),
        trim_after="2018-04-01 00:01",
    )

    assert len(cleaned) == 2
    assert cleaned[TARGET].tolist() == [1, 1]
    assert report["lookahead_context_rows_removed"] == 1
    assert report["rows_in"] == 2

# ------------------------------------------------------------
# HTTP retries and status codes
# ------------------------------------------------------------

def test_429_then_500_then_200_succeeds():
    session = FakeSession([
        FakeResponse(429, headers={"Retry-After": "1"}),
        FakeResponse(500),
        FakeResponse(200, json_body={"ok": True}),
    ])
    response = get_with_retries(session, "http://x/v1/files", describe="t")
    assert response.status_code == 200
    assert len(session.calls) == 3


def test_gives_up_after_max_attempts_and_reports_status():
    session = FakeSession([FakeResponse(503)] * http_client.MAX_ATTEMPTS)
    with pytest.raises(ApiError) as info:
        get_with_retries(session, "http://x", describe="t")
    assert info.value.status == 503
    assert len(session.calls) == http_client.MAX_ATTEMPTS


@pytest.mark.parametrize("status", [401, 403, 404, 422])
def test_client_errors_fail_at_once(status):
    session = FakeSession([FakeResponse(status, json_body={"detail": "no"})])
    with pytest.raises(ApiError) as info:
        get_with_retries(session, "http://x", describe="t")
    assert info.value.status == status
    assert len(session.calls) == 1


def test_network_error_is_retried():
    session = FakeSession([requests.ConnectionError("boom"), FakeResponse(200, json_body={})])
    assert get_with_retries(session, "http://x", describe="t").status_code == 200


def test_retry_after_header_is_honoured(monkeypatch):
    waits = []
    monkeypatch.setattr(http_client.time, "sleep", lambda s: waits.append(s))
    session = FakeSession([FakeResponse(429, headers={"Retry-After": "7"}), FakeResponse(200)])
    get_with_retries(session, "http://x", describe="t")
    assert waits == [7.0]


# ------------------------------------------------------------
# API client (load_from_api)
# ------------------------------------------------------------

def test_load_from_api_sends_key_and_pages_all_rows(api_key, monkeypatch):
    monkeypatch.setattr(extract, "PAGE_SIZE", 2)
    row = good_row()
    session = FakeSession([
        FakeResponse(200, json_body={
            "files": [{"name": "2018-04.parquet", "rows": 3}],
            "all_files": ["2018-04.parquet"], "batch_number": 7, "start_index": 0,
        }),
        FakeResponse(200, json_body={"total": 3, "records": [row, row]}),
        FakeResponse(200, json_body={"total": 3, "records": [row]}),
    ])
    frame = extract.load_from_api(session=session)
    assert len(frame) == 3
    assert set(frame["source_file"]) == {"2018-04.parquet"}
    assert frame.attrs["batch"]["batch_number"] == 7
    assert frame.attrs["batch"]["rows_extracted"] == 3
    assert len(frame.attrs["batch"]["run_id"]) == 12
    assert session.calls[0][1]["headers"]["X-API-Key"] == "test-key-123"
    assert session.calls[0][1]["params"] == {"file_count": 5}
    assert session.calls[1][1]["params"] == {"file": "2018-04.parquet", "offset": 0, "limit": 2}
    assert session.calls[2][1]["params"]["offset"] == 2


def test_load_from_api_without_key_gives_helpful_error(monkeypatch):
    monkeypatch.delenv("PUMP_API_KEY", raising=False)
    with pytest.raises(extract.DatasetAPIError, match="PUMP_API_KEY"):
        extract.load_from_api(session=FakeSession([]))


def test_load_from_api_wrong_key_fails_fast(api_key):
    session = FakeSession([FakeResponse(403, json_body={"detail": "Wrong API key."})])
    with pytest.raises(ApiError, match="403"):
        extract.load_from_api(session=session)
    assert len(session.calls) == 1




def test_load_from_api_fetches_one_lookahead_partition_for_target_labels(api_key):
    selected_row = good_row(**{TIME_COL: "2018-04-01 00:00"})
    context_row = good_row(**{TIME_COL: "2018-04-01 00:01"})
    session = FakeSession([
        FakeResponse(200, json_body={
            "files": [{"name": "sensor_part_01.parquet", "rows": 1}],
            "lookahead_file": {"name": "sensor_part_02.parquet", "rows": 1},
            "all_files": ["sensor_part_01.parquet", "sensor_part_02.parquet"],
            "batch_number": 3, "start_index": 0,
        }),
        FakeResponse(200, json_body={"total": 1, "records": [selected_row]}),
        FakeResponse(200, json_body={"total": 1, "records": [context_row]}),
    ])

    frame = extract.load_from_api(session=session, file_count=1)

    assert len(frame) == 2
    assert frame.attrs["batch"]["loaded"] == ["sensor_part_01.parquet"]
    assert frame.attrs["batch"]["context_files"] == ["sensor_part_02.parquet"]
    assert frame.attrs["batch"]["rows_selected"] == 1
    assert frame.attrs["batch"]["context_rows_extracted"] == 1
    assert frame.attrs["batch"]["end_timestamp"] == "2018-04-01T00:00:00"

# ------------------------------------------------------------
# Parquet store: reads only the row groups a page needs
# ------------------------------------------------------------

def test_read_page_returns_exact_slice_across_row_groups(tmp_path):
    table = pa.table({"timestamp": [f"t{i}" for i in range(25)], "v": list(range(25))})
    pq.write_table(table, tmp_path / "a.parquet", row_group_size=10)
    page = store.read_page("a.parquet", offset=8, limit=5, folder=tmp_path).to_pylist()
    assert [r["v"] for r in page] == [8, 9, 10, 11, 12]


def test_read_page_past_end_is_empty(tmp_path):
    pq.write_table(pa.table({"v": [1, 2]}), tmp_path / "a.parquet")
    assert store.read_page("a.parquet", offset=50, limit=5, folder=tmp_path).num_rows == 0


# ------------------------------------------------------------
# Load: CSV and SQLite
# ------------------------------------------------------------

def test_rerun_overwrites_csv_without_index_or_duplicates(tmp_path, monkeypatch):
    monkeypatch.setattr(load, "PROCESSED_CSV", tmp_path / "clean.csv")
    monkeypatch.setattr(load, "DB_PATH", tmp_path / "m.db")
    df = pd.DataFrame({"timestamp": ["2018-04-01 00:00"], "sensor_00": [1.0]})
    load.load_to_db(df)
    load.load_to_db(df)
    saved = pd.read_csv(tmp_path / "clean.csv")
    assert len(saved) == 1
    assert "Unnamed: 0" not in saved.columns
