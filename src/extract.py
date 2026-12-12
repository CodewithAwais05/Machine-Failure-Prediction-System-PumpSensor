"""
EXTRACT: read the pump data from the FastAPI service.

GET {PUMP_API_BASE_URL}/v1/batch?file_count=5          next chronological batch + look-ahead file
GET {PUMP_API_BASE_URL}/v1/records?file=&offset=&limit=   one page of rows (JSON)
Header on every call:  X-API-Key: <PUMP_API_KEY from .env>

The pipeline requests a new contiguous chronological window of partitions on each run.
It pages through only those selected files. Retries and status codes are handled by
src/http_client.py.

The one-time Kaggle download (only used by src/convert_to_parquet.py) is kept
here as download_kaggle_csv().
"""

from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
from uuid import uuid4

import numpy as np
import pandas as pd
import requests

from src.config import (
    REQUIRED_COLS,
    SENSOR_COLS,
    STATUS_COL,
    RANDOM_STATE,
    IQR_MULTIPLIER,
)
from src.http_client import ApiError, get_with_retries
from src.settings import get_settings

PAGE_SIZE = 5000          # the server accepts at most this many rows per call
SOURCE_FILE_COL = "source_file"


class DatasetAPIError(ApiError):
    """Kept as a name the rest of the code already uses."""


# ============================================================
# FASTAPI SOURCE (the pipeline's normal input)
# ============================================================

def _api_headers() -> dict:
    settings = get_settings()
    if settings.pump_api_key is None or not settings.pump_api_key.get_secret_value().strip():
        raise DatasetAPIError(
            "No PUMP_API_KEY found. Add PUMP_API_KEY=<your key> to the .env file "
            "(see .env.example) or to Streamlit Secrets."
        )
    return {"X-API-Key": settings.pump_api_key.get_secret_value()}


def check_api_status(session=None) -> dict:
    """Check API reachability and whether the configured key can access protected routes."""
    base = get_settings().pump_api_base_url.rstrip("/")
    session = session or requests.Session()

    try:
        health = session.get(f"{base}/health", timeout=(3, 5))
        if health.status_code != 200:
            return {
                "reachable": False, "authenticated": False,
                "message": f"Health endpoint returned HTTP {health.status_code}.",
                "files_available": 0,
            }

        try:
            headers = _api_headers()
        except DatasetAPIError as exc:
            return {
                "reachable": True, "authenticated": False,
                "message": str(exc), "files_available": 0,
            }

        protected = session.get(f"{base}/v1/files", headers=headers, timeout=(3, 10))
        if protected.status_code != 200:
            return {
                "reachable": True, "authenticated": False,
                "message": f"Protected API route returned HTTP {protected.status_code}.",
                "files_available": 0,
            }

        return {
            "reachable": True, "authenticated": True,
            "message": "API online; API key accepted.",
            "files_available": len(protected.json().get("files", [])),
        }
    except requests.RequestException as exc:
        return {
            "reachable": False, "authenticated": False,
            "message": f"API is unreachable: {exc.__class__.__name__}.",
            "files_available": 0,
        }


def load_from_api(session=None, file_count=5) -> pd.DataFrame:
    """Fetch one contiguous chronological batch from the authenticated API."""
    base = get_settings().pump_api_base_url.rstrip("/")
    session = session or requests.Session()
    headers = _api_headers()
    started_at = datetime.now(timezone.utc)

    batch = get_with_retries(
        session, f"{base}/v1/batch", headers=headers, describe="pick chronological batch",
        params={"file_count": file_count},
    ).json()
    files = batch.get("files", [])
    lookahead_file = batch.get("lookahead_file")
    if not files:
        raise DatasetAPIError("The API has no parquet files. Put them in data/raw/.")

    selected_names = [f["name"] for f in files]
    files_to_read = files + ([lookahead_file] if lookahead_file else [])

    frames = []
    for info in files_to_read:
        name = info["name"]
        offset = 0
        pieces = []
        while True:
            page = get_with_retries(
                session,
                f"{base}/v1/records",
                headers=headers,
                params={"file": name, "offset": offset, "limit": PAGE_SIZE},
                describe=f"read page of {name}",
            ).json()

            rows = page["records"]
            if not rows:
                break
            pieces.append(pd.DataFrame(rows))
            offset += len(rows)
            if offset >= page["total"]:
                break

        if pieces:
            frame = pd.concat(pieces, ignore_index=True)
            frame[SOURCE_FILE_COL] = name
            frames.append(frame)

    if not frames:
        raise DatasetAPIError("The API returned no rows.")

    out = pd.concat(frames, ignore_index=True)
    if "timestamp" in out.columns:
        out = out.sort_values("timestamp", kind="stable").reset_index(drop=True)

    selected_mask = out[SOURCE_FILE_COL].isin(selected_names)
    selected_timestamps = (
        pd.to_datetime(out.loc[selected_mask, "timestamp"], errors="coerce")
        if "timestamp" in out else pd.Series(dtype="datetime64[ns]")
    )
    start_time = selected_timestamps.min() if not selected_timestamps.empty else pd.NaT
    end_time = selected_timestamps.max() if not selected_timestamps.empty else pd.NaT
    batch_meta = {
        "run_id": uuid4().hex[:12],
        "started_at": started_at.isoformat(timespec="seconds"),
        "batch_number": batch.get("batch_number"),
        "start_index": batch.get("start_index"),
        "file_count": len(files),
        "loaded": selected_names,
        "context_files": [lookahead_file["name"]] if lookahead_file else [],
        "all": batch.get("all_files", []),
        "rows_extracted": int(len(out)),
        "rows_selected": int(selected_mask.sum()),
        "context_rows_extracted": int((~selected_mask).sum()),
        "start_timestamp": start_time.isoformat() if pd.notna(start_time) else None,
        "end_timestamp": end_time.isoformat() if pd.notna(end_time) else None,
    }
    out.attrs["batch"] = batch_meta
    return out


# ============================================================
# FRAME CHECKS (shared by CSV and API input)
# ============================================================

def extract_frame(df: pd.DataFrame, inject_noise: bool = False, noise_level: float = 1.0) -> pd.DataFrame:
    """Column checks and optional demo noise, applied to any raw frame."""

    if df.empty:
        raise ValueError("The input has no rows.")

    df = df.copy()
    df.columns = df.columns.astype(str).str.strip()
    if df.columns.duplicated().any():
        duplicates = df.columns[df.columns.duplicated()].unique().tolist()
        raise ValueError(f"Input contains duplicate column names: {duplicates}")
    df = df.drop(columns=[c for c in df.columns if c.startswith("Unnamed")])

    missing = [c for c in REQUIRED_COLS if c not in df.columns]
    if missing:
        raise ValueError(f"Input is missing expected columns: {missing}")

    if inject_noise:
        df = inject_demo_noise(df, level=noise_level)

    return df


def extract_csv(source, inject_noise: bool = False, noise_level: float = 1.0) -> pd.DataFrame:
    """Read a CSV file (offline checks)."""
    return extract_frame(pd.read_csv(source), inject_noise, noise_level)


def inject_demo_noise(df: pd.DataFrame, level: float = 1.0, seed: int = RANDOM_STATE) -> pd.DataFrame:
    """
    DEMO ONLY - corrupt a copy of the data the way real sensors fail:
    dropouts (NaN), extreme spikes, sentinel -999, messy status text, duplicate rows.
    Only NORMAL rows are corrupted, so the BROKEN rows and recovery phases stay untouched.
    """

    rng = np.random.default_rng(seed)
    out = df.copy()

    normal_idx = np.flatnonzero(
        out[STATUS_COL].astype("string").str.strip().str.upper().eq("NORMAL").fillna(False).to_numpy()
    )

    def pick(fraction: float) -> np.ndarray:
        size = min(max(1, int(len(normal_idx) * fraction * level)), len(normal_idx))
        return rng.choice(normal_idx, size=size, replace=False)

    for col in SENSOR_COLS:
        out[col] = pd.to_numeric(out[col], errors="coerce").astype(float)

        if out[col].notna().sum() == 0:
            continue

        j = out.columns.get_loc(col)

        std = out[col].std()
        top = out[col].max()
        q1, q3 = out[col].quantile([0.25, 0.75])
        fence = q3 + (IQR_MULTIPLIER + 0.5) * (q3 - q1)

        out.iloc[pick(0.008), j] = np.nan

        idx = pick(0.004)
        out.iloc[idx, j] = np.maximum(top + rng.uniform(10, 20, len(idx)) * std, fence)

        out.iloc[pick(0.0008), j] = -999.0

    j = out.columns.get_loc(STATUS_COL)
    out[STATUS_COL] = out[STATUS_COL].astype(object)
    out.iloc[pick(0.002), j] = " normal "

    duplicates = out.sample(frac=min(0.003 * level, 0.5), random_state=seed)

    out = (
        pd.concat([out, duplicates])
        .sort_index(kind="stable")
        .reset_index(drop=True)
    )

    return out
