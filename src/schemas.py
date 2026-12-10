"""
PYDANTIC VALIDATION (Pydantic v2).

Two contracts, applied at two points of the pipeline:

  RawRecord      - checks the EXTRACTED data before cleaning:
                   timestamp is a real date, machine_status is a known value,
                   each sensor is a finite number or empty, and no sensor holds
                   the -999 sentinel or a value outside VALID_RANGES.
                   Empty sensor cells are allowed here; cleaning fills them.

  MachineRecord  - checks the CLEANED output before it is saved:
                   no missing or infinite values, valid status, 0/1 target.

Rows that break a contract are QUARANTINED with the reason (row number,
field, constraint). They are never silently dropped.
"""

from datetime import datetime
from typing import Optional, Tuple, Type

import numpy as np
import pandas as pd
from pydantic import BaseModel, Field, ValidationError, create_model, field_validator

from src.extract import SOURCE_FILE_COL  # noqa: E402  (column name shared with the API client)
from src.config import (
    SENSOR_COLS,
    TIME_COL,
    STATUS_COL,
    TARGET,
    VALID_STATUS,
    SENTINEL_VALUES,
    VALID_RANGES,
)


# ============================================================
# RAW INPUT CONTRACT (before cleaning)
# ============================================================

def _check_status(value: str) -> str:
    if value.strip().upper() not in VALID_STATUS:
        raise ValueError(f"unknown machine_status {value!r}; expected one of {VALID_STATUS}")
    return value


def _check_sensor(value, info):
    if value is None:                       # empty cell: cleaning will fill it
        return value
    if value in SENTINEL_VALUES:            # -999 means "no reading", never a real value
        raise ValueError(f"sentinel value {value:g} is not a real sensor reading")
    bounds = VALID_RANGES.get(info.field_name)
    if bounds:
        lower, upper = bounds
        if (lower is not None and value < lower) or (upper is not None and value > upper):
            raise ValueError(f"outside the valid range {bounds}")
    return value


_raw_fields = {
    TIME_COL: (datetime, ...),
    STATUS_COL: (str, ...),
}
for _col in SENSOR_COLS:
    _raw_fields[_col] = (Optional[float], Field(default=None, allow_inf_nan=False))

RawRecord = create_model(
    "RawRecord",
    __validators__={
        "check_status": field_validator(STATUS_COL, mode="after")(
            lambda cls, v: _check_status(v)),
        "check_sensors": field_validator(*SENSOR_COLS, mode="after")(_check_sensor),
    },
    **_raw_fields,
)


# ============================================================
# CLEANED OUTPUT CONTRACT (before saving)
# ============================================================

_out_fields = {
    TIME_COL: (datetime, ...),
    STATUS_COL: (str, Field(pattern="^(" + "|".join(VALID_STATUS) + ")$")),
    TARGET: (int, Field(ge=0, le=1)),
}
for _col in SENSOR_COLS:
    _out_fields[_col] = (float, Field(allow_inf_nan=False))

MachineRecord = create_model("MachineRecord", **_out_fields)


# ============================================================
# VALIDATION ENGINE
# ============================================================

def _quarantine(
    df: pd.DataFrame,
    model: Type[BaseModel],
    stage: str,
    max_reported: int = 1000,
    chunk_size: int = 20_000,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Validate each row of df against model.

    Rows are converted to dicts in chunks (memory stays low on 220k rows).
    NaN is converted to None so an empty cell is reported as a missing value,
    not as an invalid float.
    """

    fields = [f for f in model.model_fields if f in df.columns]

    ok = np.ones(len(df), dtype=bool)
    rejected = []

    for start in range(0, len(df), chunk_size):

        block = df.iloc[start:start + chunk_size][fields]
        block = block.astype(object).where(block.notna(), None)

        for offset, record in enumerate(block.to_dict("records")):
            try:
                model.model_validate(record)

            except ValidationError as exc:
                i = start + offset
                ok[i] = False

                if len(rejected) < max_reported:
                    reason = "; ".join(
                        f"{'.'.join(str(p) for p in err['loc'])}: "
                        f"{err['msg'].removeprefix('Value error, ')}"
                        for err in exc.errors()
                    )
                    rejected.append({
                        "stage": stage,
                        "source_file": str(df[SOURCE_FILE_COL].iat[i]) if SOURCE_FILE_COL in df.columns else "",
                        "row_index": int(df.index[i]),
                        "reason": reason,
                    })

    valid_df = df.loc[ok].reset_index(drop=True)

    rejected_df = pd.DataFrame(rejected, columns=["stage", "source_file", "row_index", "reason"])

    # keep the true total even if the detail list was capped
    rejected_df.attrs["total_rejected"] = int((~ok).sum())

    return valid_df, rejected_df


def validate_raw_dataframe(df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Validate the extracted data (before cleaning). Returns (valid_df, rejected_df)."""
    return _quarantine(df, RawRecord, stage="raw input")


def validate_dataframe(df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Validate the cleaned output (before saving). Returns (valid_df, rejected_df)."""
    return _quarantine(df, MachineRecord, stage="after cleaning")


def combine_rejections(*rejected_frames: pd.DataFrame) -> pd.DataFrame:
    """Merge quarantine tables from several stages into one, keeping the true total."""
    combined = pd.concat(rejected_frames, ignore_index=True)
    combined.attrs["total_rejected"] = sum(
        f.attrs.get("total_rejected", len(f)) for f in rejected_frames
    )
    return combined
