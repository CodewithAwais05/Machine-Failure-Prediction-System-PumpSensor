"""The FastAPI service: status codes, paging, live data changes, rate limit, 500 handling."""

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import pytest
from fastapi.testclient import TestClient

import api.main as api_main
import src.parquet_store as store

KEY = "test-key-123"
AUTH = {"X-API-Key": KEY}


@pytest.fixture
def folder(tmp_path, monkeypatch):
    """A temporary data/parquet folder with one file of 25 rows (3 row groups)."""
    monkeypatch.setenv("PUMP_API_KEY", KEY)
    monkeypatch.setattr(store, "PARQUET_DIR", tmp_path)
    table = pa.table({"timestamp": [f"2018-04-01 00:{i:02d}" for i in range(25)],
                      "sensor_00": [float(i) for i in range(25)],
                      "machine_status": ["NORMAL"] * 25})
    pq.write_table(table, tmp_path / "2018-04.parquet", row_group_size=10)
    api_main._hits.clear()
    api_main._next_batch_start = 0
    api_main._batch_number = 0
    return tmp_path


@pytest.fixture
def client(folder):
    return TestClient(api_main.app)


# ----- authentication -----

def test_health_needs_no_key(client):
    assert client.get("/health").status_code == 200


def test_no_key_is_401(client):
    assert client.get("/v1/files").status_code == 401


def test_wrong_key_is_403(client):
    assert client.get("/v1/files", headers={"X-API-Key": "nope"}).status_code == 403


def test_server_without_key_configured_is_503(folder, monkeypatch):
    monkeypatch.delenv("PUMP_API_KEY", raising=False)
    client = TestClient(api_main.app)
    assert client.get("/v1/files", headers=AUTH).status_code == 503


# ----- listing and data changes -----

def test_files_lists_row_counts(client):
    body = client.get("/v1/files", headers=AUTH).json()
    assert body["files"][0]["name"] == "2018-04.parquet"
    assert body["files"][0]["rows"] == 25


def test_new_file_appears_without_restart(client, folder):
    before = len(client.get("/v1/files", headers=AUTH).json()["files"])
    pq.write_table(pa.table({"timestamp": ["2018-05-01 00:00"], "sensor_00": [9.0]}),
                   folder / "2018-05.parquet")
    after = client.get("/v1/files", headers=AUTH).json()["files"]
    assert len(after) == before + 1
    assert any(f["name"] == "2018-05.parquet" for f in after)


def test_batch_advances_through_contiguous_chronological_partitions(client, folder):
    for month in ("2018-05", "2018-06", "2018-07"):
        pq.write_table(
            pa.table({
                "timestamp": [f"{month}-01 00:00"],
                "sensor_00": [1.0],
                "machine_status": ["NORMAL"],
            }),
            folder / f"{month}.parquet",
        )

    first = client.get("/v1/batch", headers=AUTH, params={"file_count": 2}).json()
    second = client.get("/v1/batch", headers=AUTH, params={"file_count": 2}).json()
    third = client.get("/v1/batch", headers=AUTH, params={"file_count": 2}).json()

    assert [f["name"] for f in first["files"]] == ["2018-04.parquet", "2018-05.parquet"]
    assert [f["name"] for f in second["files"]] == ["2018-06.parquet", "2018-07.parquet"]
    assert [f["name"] for f in third["files"]] == ["2018-04.parquet", "2018-05.parquet"]
    assert first["lookahead_file"]["name"] == "2018-06.parquet"
    assert second["lookahead_file"] is None
    assert first["batch_number"] == 1
    assert second["batch_number"] == 2


# ----- records and paging -----

def test_records_page_returns_exact_rows(client):
    body = client.get("/v1/records", headers=AUTH,
                      params={"file": "2018-04.parquet", "offset": 8, "limit": 4}).json()
    assert body["total"] == 25
    assert [r["sensor_00"] for r in body["records"]] == [8.0, 9.0, 10.0, 11.0]


def test_records_past_end_is_empty_list(client):
    body = client.get("/v1/records", headers=AUTH,
                      params={"file": "2018-04.parquet", "offset": 100, "limit": 5}).json()
    assert body["records"] == []


def test_unknown_file_is_404(client):
    r = client.get("/v1/records", headers=AUTH, params={"file": "1999-01.parquet"})
    assert r.status_code == 404


@pytest.mark.parametrize("params", [
    {"file": "../secret.parquet"},
    {"file": "2018-04.parquet", "limit": 99999},
    {"file": "2018-04.parquet", "offset": -1},
    {"file": "2018-04.parquet", "limit": 0},
])
def test_bad_parameters_are_422(client, params):
    assert client.get("/v1/records", headers=AUTH, params=params).status_code == 422


def test_nan_is_sent_as_null(folder, client):
    pq.write_table(pa.table({"timestamp": ["t"], "sensor_00": pa.array([None], type=pa.float64())}),
                   folder / "gap.parquet")
    body = client.get("/v1/records", headers=AUTH, params={"file": "gap.parquet"}).json()
    assert body["records"][0]["sensor_00"] is None


# ----- rate limit and unexpected errors -----

def test_rate_limit_returns_429_with_retry_after(folder, monkeypatch, client):
    monkeypatch.setenv("API_RATE_LIMIT_PER_MINUTE", "2")
    assert client.get("/v1/files", headers=AUTH).status_code == 200
    assert client.get("/v1/files", headers=AUTH).status_code == 200
    r = client.get("/v1/files", headers=AUTH)
    assert r.status_code == 429
    assert int(r.headers["Retry-After"]) >= 1


def test_unexpected_error_is_500_with_generic_message(folder, monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("disk on fire")
    monkeypatch.setattr(api_main, "read_page", boom)
    client = TestClient(api_main.app, raise_server_exceptions=False)
    r = client.get("/v1/records", headers=AUTH, params={"file": "2018-04.parquet"})
    assert r.status_code == 500
    assert r.json() == {"detail": "Internal server error."}
