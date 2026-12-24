# Phase 01 API Guide

This document describes the FastAPI service implemented in `api/main.py` and the related runtime settings in `src/settings.py`.

## Service overview

The service provides access to chronological Parquet partitions stored under `data/raw/`. It exposes a health check and three versioned data endpoints.

When running locally from the repository root, the service can be started with:

```bash
uvicorn api.main:app --host 127.0.0.1 --port 8000
```

FastAPI's interactive documentation is available at `http://127.0.0.1:8000/docs`.

## Endpoints

| Method and path | Purpose | Authentication |
|---|---|---|
| `GET /health` | Returns the service health status. | Not required |
| `GET /v1/files` | Lists the available Parquet files. | API key required |
| `GET /v1/batch` | Selects the next contiguous chronological window of partitions. | API key required |
| `GET /v1/records` | Returns a page of records from one Parquet file. | API key required |

### Health check

Request:

```http
GET /health
```

A successful response is:

```json
{"status": "ok"}
```

### List available files

Request:

```http
GET /v1/files
X-API-Key: <your-api-key>
```

The response contains a `files` list. The service reads the available file list when the endpoint is called.

### Select a chronological batch

Request:

```http
GET /v1/batch?file_count=5
X-API-Key: <your-api-key>
```

- `file_count` is optional and defaults to `5`.
- The accepted range is `1` through `24`.
- The endpoint selects consecutive chronological Parquet partitions.
- Demo files whose names start with `demo-` are excluded from the batch selection.
- The response includes the selected `files`, `batch_number`, `start_index`, `file_count`, the ordered `all_files` list, and a `lookahead_file` when one is available.

### Read a page of records

Request:

```http
GET /v1/records?file=<partition-name>&offset=0&limit=1000
X-API-Key: <your-api-key>
```

| Parameter | Default | Constraint / meaning |
|---|---:|---|
| `file` | Required | Parquet file name to read |
| `offset` | `0` | Must be zero or greater; number of rows to skip |
| `limit` | `1000` | Must be between `1` and `5000`; number of rows requested |

The response includes the file name, offset, requested limit, total row count, and the returned `records`. Non-finite floating-point values are represented as JSON `null`.

## Authentication and rate limiting

The versioned `/v1` endpoints require the `X-API-Key` HTTP header. The server compares the supplied key with the `PUMP_API_KEY` setting. The health endpoint does not require this key.

The project settings also include `PUMP_API_BASE_URL` for the API base URL and `API_RATE_LIMIT_PER_MINUTE` for the per-key request limit. The configured rate-limit default in `src/settings.py` is 300 requests per minute.

Keep real API keys in the local `.env` file or the deployment's secret settings. Do not commit real credentials to the repository.

## Error responses

The service uses these status codes:

| Status | Meaning |
|---:|---|
| `200` | Request succeeded |
| `401` | API key header is missing |
| `403` | API key is incorrect |
| `404` | Requested Parquet file does not exist |
| `422` | Invalid query parameter or file name |
| `429` | Per-key rate limit reached; a `Retry-After` header is sent |
| `500` | Unexpected server error |
| `503` | Server does not have `PUMP_API_KEY` configured |

## Implementation references

- `api/main.py` — FastAPI application, endpoints, authentication, rate limiting and error handling.
- `src/settings.py` — environment-backed API settings.
- `src/parquet_store.py` — Parquet file listing, resolution and paginated reads.
- `src/api_runtime.py` — starts the API inside the Streamlit process for the application runtime.

This guide documents the current implementation; it does not add or change API routes, request handling, authentication, data processing or application behaviour.
