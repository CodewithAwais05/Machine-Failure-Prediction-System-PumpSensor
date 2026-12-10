"""
DEMO: add a parquet file with deliberately bad rows, so Pydantic has something to reject.

    python -m scripts.make_demo_bad_rows            # create data/raw/demo-bad-rows.parquet
    python -m scripts.make_demo_bad_rows --remove   # delete it again

The API serves the new file on its next call, so no restart is needed.
The three bad rows break three different rules:
  1. sensor_04 = -999          -> "sentinel value -999 is not a real sensor reading"
  2. machine_status = BOGUS    -> "unknown machine_status 'BOGUS'"
  3. timestamp = not-a-date    -> "timestamp: Input should be a valid datetime"
"""

import argparse
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from src.config import ALL_SENSOR_COLS, PARQUET_DIR, STATUS_COL, TIME_COL

DEMO_FILE = PARQUET_DIR / "demo-bad-rows.parquet"


def make_rows() -> pd.DataFrame:
    base = {c: 100.0 for c in ALL_SENSOR_COLS}
    base["sensor_15"] = None
    rows = [
        {**base, TIME_COL: "2018-08-31 23:58:00", STATUS_COL: "NORMAL", "sensor_04": -999.0},
        {**base, TIME_COL: "2018-08-31 23:59:00", STATUS_COL: "BOGUS"},
        {**base, TIME_COL: "not-a-date", STATUS_COL: "NORMAL"},
    ]
    return pd.DataFrame(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description="Create or remove the demo file of bad rows.")
    parser.add_argument("--remove", action="store_true", help="delete the demo file")
    args = parser.parse_args()

    if args.remove:
        Path(DEMO_FILE).unlink(missing_ok=True)
        print(f"Removed {DEMO_FILE}")
        return

    PARQUET_DIR.mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.Table.from_pandas(make_rows(), preserve_index=False), DEMO_FILE)
    print(f"Wrote {DEMO_FILE} with 3 bad rows. Re-run the pipeline to see them quarantined.")


if __name__ == "__main__":
    main()
