"""
FastAPI service that serves chronological pump sensor partitions stored in data/raw/.

Run it from the project folder:

    uvicorn api.main:app --port 8000

Endpoints
---------
GET /health                              no key needed; returns {"status": "ok"}
GET /v1/files                            list parquet files (read fresh on every call)
GET /v1/batch?file_count=5                 next contiguous chronological partition window
GET /v1/records?file=&offset=&limit=     one page of rows from one file (JSON)

Every /v1 call needs the header   X-API-Key: <PUMP_API_KEY from .env>

Status codes
------------
200  success
401  no X-API-Key header
403  wrong key
404  file does not exist
422  bad parameters (file name, offset < 0, limit outside 1..5000)
429  too many requests for this key in the last minute (Retry-After header is sent)
500  unexpected server error (logged; the client gets a generic message)
503  server has no PUMP_API_KEY configured
"""

import hmac
import logging
import math
import threading
import time
from collections import defaultdict, deque
from typing import Optional

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request
from fastapi.responses import JSONResponse
import pyarrow.parquet as pq

from src.parquet_store import (
    FILE_NAME_RE,
    InvalidFileNameError,
    UnknownFileError,
    list_files,
    read_page,
    resolve,
)
from src.settings import get_settings

log = logging.getLogger("pump_api")

MAX_PAGE = 5000
WINDOW_S = 60.0

app = FastAPI(
    title="Pump Sensor Data API",
    version="1.0.0",
    description="Serves chronological Parquet partitions of the pump sensor dataset.",
)


# ============================================================
# AUTHENTICATION AND RATE LIMIT
# ============================================================

_hits = defaultdict(deque)          # key id -> timestamps of recent calls
_hits_lock = threading.Lock()


def require_api_key(x_api_key: Optional[str] = Header(default=None)) -> str:
    settings = get_settings()
    expected = settings.pump_api_key.get_secret_value() if settings.pump_api_key else ""

    if not expected:
        raise HTTPException(status_code=503, detail="The server has no PUMP_API_KEY configured.")
    if x_api_key is None:
        raise HTTPException(status_code=401, detail="Missing X-API-Key header.")
    if not hmac.compare_digest(x_api_key, expected):
        raise HTTPException(status_code=403, detail="Wrong API key.")
    return x_api_key


def rate_limit(api_key: str = Depends(require_api_key)) -> None:
    limit = get_settings().api_rate_limit_per_minute
    now = time.monotonic()
    key_id = str(hash(api_key))

    with _hits_lock:
        window = _hits[key_id]
        while window and now - window[0] > WINDOW_S:
            window.popleft()
        if len(window) >= limit:
            retry_after = max(1, int(WINDOW_S - (now - window[0])) + 1)
            raise HTTPException(
                status_code=429,
                detail=f"Rate limit of {limit} requests per minute reached.",
                headers={"Retry-After": str(retry_after)},
            )
        window.append(now)


# ============================================================
# ERROR HANDLING
# ============================================================

@app.exception_handler(Exception)
async def unhandled_error(request: Request, exc: Exception):
    log.exception("Unhandled error on %s", request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Internal server error."})


# ============================================================
# ENDPOINTS
# ============================================================

@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/v1/files", dependencies=[Depends(rate_limit)])
def files() -> dict:
    return {"files": list_files()}


_batch_lock = threading.Lock()
_next_batch_start = 0
_batch_number = 0


@app.get("/v1/batch", dependencies=[Depends(rate_limit)])
def batch(
    file_count: int = Query(
        5, ge=1, le=24,
        description="Number of consecutive chronological parquet partitions to extract (1..24).",
    ),
) -> dict:
    """
    Return a contiguous chronological window of parquet partitions.

    The next request advances through the ordered partitions. Windows may
    overlap when needed (for example, 24 files out of 25), but consecutive
    requests always select a different window when at least two windows exist.
    Demo files are excluded because they are not part of the chronological source.
    """
    global _next_batch_start, _batch_number

    infos = {f["name"]: f for f in list_files()}
    names = sorted(n for n in infos if not n.startswith("demo-"))
    if not names:
        return {
            "files": [], "all_files": [], "batch_number": _batch_number,
            "start_index": 0, "file_count": 0,
        }

    count = min(file_count, len(names))
    with _batch_lock:
        max_start = max(0, len(names) - count)
        start = min(_next_batch_start, max_start)
        selected_names = names[start:start + count]
        _batch_number += 1

        # Advance by a full batch when possible. If only a few distinct
        # windows exist, advance by one partition so the next batch still differs.
        step = max(1, min(count, max_start))
        next_start = start + step
        _next_batch_start = 0 if next_start > max_start else next_start

        batch_number = _batch_number

    lookahead_file = infos[names[start + count]] if start + count < len(names) else None

    return {
        "files": [infos[n] for n in selected_names],
        "lookahead_file": lookahead_file,
        "all_files": names,
        "batch_number": batch_number,
        "start_index": start,
        "file_count": len(selected_names),
    }


@app.get("/v1/records", dependencies=[Depends(rate_limit)])
def records(
    file: str = Query(..., pattern=FILE_NAME_RE.pattern, description="File name, e.g. 2018-04.parquet"),
    offset: int = Query(0, ge=0, description="Number of rows to skip"),
    limit: int = Query(1000, ge=1, le=MAX_PAGE, description="Rows to return (max 5000)"),
) -> dict:
    try:
        path = resolve(file)
    except UnknownFileError:
        raise HTTPException(status_code=404, detail=f"No file named {file!r}.")
    except InvalidFileNameError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    total = pq.ParquetFile(path).metadata.num_rows
    table = read_page(file, offset, limit)

    rows = []
    for row in table.to_pylist():
        rows.append({k: _json_safe(v) for k, v in row.items()})

    return {
        "file": file,
        "offset": offset,
        "limit": limit,
        "total": total,
        "records": rows,
    }


def _json_safe(value):
    """JSON cannot hold NaN or infinity: send them as null."""
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value
