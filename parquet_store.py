"""
Reads the Parquet partitions in data/raw/ on every call.

Nothing is cached: a file you add, replace or delete is visible to the next
request. Row groups let us read only the part of a file a page needs.
"""

import re
from pathlib import Path
from typing import List, Optional

import pyarrow as pa
import pyarrow.parquet as pq

from src.config import PARQUET_DIR

# Allowed file names: letters, digits, dash, underscore, then .parquet (no slashes, no "..")
FILE_NAME_RE = re.compile(r"^[A-Za-z0-9_-]+\.parquet$")


class UnknownFileError(LookupError):
    pass


class InvalidFileNameError(ValueError):
    pass


def is_valid_file_name(name: str) -> bool:
    return bool(FILE_NAME_RE.fullmatch(name))


def list_files(folder: Optional[Path] = None) -> List[dict]:
    """Describe every parquet file in the folder, read fresh each time."""
    folder = folder or PARQUET_DIR
    if not folder.exists():
        return []

    files = []
    for path in sorted(folder.glob("*.parquet")):
        meta = pq.ParquetFile(path).metadata
        files.append({
            "name": path.name,
            "rows": meta.num_rows,
            "size_bytes": path.stat().st_size,
            "row_groups": meta.num_row_groups,
        })
    return files


def resolve(name: str, folder: Optional[Path] = None) -> Path:
    folder = folder or PARQUET_DIR
    if not is_valid_file_name(name):
        raise InvalidFileNameError(f"invalid file name {name!r}")
    path = folder / name
    if not path.is_file():
        raise UnknownFileError(name)
    return path


def read_page(name: str, offset: int, limit: int, folder: Optional[Path] = None) -> pa.Table:
    """
    Return rows [offset, offset + limit) of one parquet file.
    Only the row groups that overlap the page are read from disk.
    """
    path = resolve(name, folder)
    pf = pq.ParquetFile(path)
    total = pf.metadata.num_rows
    end = min(offset + limit, total)

    if offset >= total:
        return pf.schema_arrow.empty_table()

    pieces: List[pa.Table] = []
    start_row = 0
    for group in range(pf.metadata.num_row_groups):
        n = pf.metadata.row_group(group).num_rows
        g_start, g_end = start_row, start_row + n
        start_row = g_end

        if g_end <= offset or g_start >= end:
            continue

        table = pf.read_row_group(group)
        lo = max(offset, g_start) - g_start
        hi = min(end, g_end) - g_start
        pieces.append(table.slice(lo, hi - lo))

    return pa.concat_tables(pieces) if pieces else pf.schema_arrow.empty_table()


