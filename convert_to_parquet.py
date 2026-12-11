"""
ONE-TIME CONVERSION: split data/raw/sensor.csv into monthly parquet files.

    python -m src.convert_to_parquet               # uses data/raw/sensor.csv (downloads it if missing)
    python -m src.convert_to_parquet --csv my.csv  # use another CSV

Output (data/parquet/):
    2018-04.parquet, 2018-05.parquet, ... one file per calendar month
    manifest.json                       row counts and time range of every file

The CSV is read in chunks, so it never has to fit in memory at once.
Every file keeps the original column names, the timestamp text, and the
machine_status text, exactly as in the CSV.
"""

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from src.config import PARQUET_DIR, PARQUET_ROW_GROUP_ROWS, RAW_CSV, REQUIRED_COLS, TIME_COL
from src.extract import ensure_raw_csv

CHUNK_ROWS = 50_000


def convert(csv_path: Path, out_dir: Path = PARQUET_DIR, row_group_rows: int = PARQUET_ROW_GROUP_ROWS) -> dict:
    csv_path = Path(csv_path)
    out_dir.mkdir(parents=True, exist_ok=True)

    # start from a clean folder so no old month survives a new split
    for old in out_dir.glob("*.parquet"):
        old.unlink()
    (out_dir / "manifest.json").unlink(missing_ok=True)

    writers: dict = {}
    schema = None
    total_in = 0

    try:
        for chunk in pd.read_csv(csv_path, chunksize=CHUNK_ROWS):
            chunk.columns = chunk.columns.astype(str).str.strip()
            chunk = chunk.drop(columns=[c for c in chunk.columns if c.startswith("Unnamed")])

            missing = [c for c in REQUIRED_COLS if c not in chunk.columns]
            if missing:
                raise ValueError(f"CSV is missing expected columns: {missing}")

            total_in += len(chunk)
            months = pd.to_datetime(chunk[TIME_COL], errors="coerce").dt.strftime("%Y-%m")

            if months.isna().any():
                bad = int(months.isna().sum())
                raise ValueError(f"{bad} rows have a timestamp that is not a date. Fix the CSV first.")

            for month, part in chunk.groupby(months, sort=True):
                table = pa.Table.from_pandas(part.reset_index(drop=True), preserve_index=False)

                if schema is None:
                    schema = table.schema
                table = table.select(schema.names).cast(schema)

                if month not in writers:
                    path = out_dir / f"{month}.parquet"
                    writers[month] = (pq.ParquetWriter(path, schema, compression="zstd"), path)

                writers[month][0].write_table(table, row_group_size=row_group_rows)
    finally:
        for writer, _ in writers.values():
            writer.close()

    files = []
    for month in sorted(writers):
        path = writers[month][1]
        meta = pq.ParquetFile(path).metadata
        stamps = pq.read_table(path, columns=[TIME_COL]).column(TIME_COL).to_pylist()
        files.append({
            "name": path.name,
            "rows": meta.num_rows,
            "row_groups": meta.num_row_groups,
            "first_timestamp": stamps[0],
            "last_timestamp": stamps[-1],
        })

    rows_out = sum(f["rows"] for f in files)
    if rows_out != total_in:
        raise RuntimeError(f"Row count mismatch: read {total_in} from CSV, wrote {rows_out} to parquet.")

    manifest = {
        "source_csv": csv_path.name,
        "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "rows_total": rows_out,
        "files": files,
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description="Split sensor.csv into monthly parquet files.")
    parser.add_argument("--csv", type=Path, default=None,
                        help="CSV to convert (default: data/raw/sensor.csv, downloaded from Kaggle if missing)")
    args = parser.parse_args()

    csv_path = args.csv or ensure_raw_csv(RAW_CSV)
    manifest = convert(csv_path)

    print(f"Converted {csv_path} -> {PARQUET_DIR}")
    for f in manifest["files"]:
        print(f"  {f['name']:<14} {f['rows']:>8,} rows  {f['first_timestamp']} .. {f['last_timestamp']}")
    print(f"Total: {manifest['rows_total']:,} rows in {len(manifest['files'])} files")


if __name__ == "__main__":
    main()
