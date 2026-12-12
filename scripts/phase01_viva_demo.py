"""Live CSV reload demonstration for the Phase 01 professor rubric.

Run after the Streamlit ETL pipeline has completed:
    python -m scripts.phase01_viva_demo
"""
from __future__ import annotations

import pandas as pd

from src.config import PROCESSED_CSV


def main() -> int:
    if not PROCESSED_CSV.exists():
        raise FileNotFoundError(
            f"Processed CSV not found at {PROCESSED_CSV}. Run the Phase 01 pipeline first."
        )

    frame = pd.read_csv(PROCESSED_CSV)
    print("Phase 01 — CSV reload demonstration")
    print(f"File: {PROCESSED_CSV}")
    print(f"Rows reloaded: {len(frame):,}")
    print(f"Columns reloaded: {len(frame.columns)}")
    print(f"Index column present: {any(str(c).startswith('Unnamed:') for c in frame.columns)}")
    print("\nFirst five rows:")
    print(frame.head().to_string(index=False))
    print(
        "\nRerun behavior: load_to_db uses DataFrame.to_csv(index=False), "
        "which overwrites the output file. It does not append a second copy. "
        "SQLite uses if_exists='replace' for the same reason."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
