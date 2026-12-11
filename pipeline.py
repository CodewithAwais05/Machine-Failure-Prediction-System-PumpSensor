import pandas as pd

from src.config import (
    SENSOR_COLS,
    ENGINEERED_NUMERIC_COLS,
    TARGET,
    HORIZON_MIN,
)

from src.extract import extract_csv, extract_frame, load_from_api, SOURCE_FILE_COL
from src.clean import clean_data
from src.schemas import validate_raw_dataframe, validate_dataframe, combine_rejections
from src.features import engineer_features
from src import eda
from src.load import load_to_db


def run_pipeline(
    source=None,
    save=True,
    inject_noise=False,
    noise_level=1.0,
    make_figs=True,
    file_count=5,
):
    """
    Full ETL + EDA pipeline on the backend pump dataset.

    Args:
        source:       None (default) = read a chronological parquet batch through
                      the FastAPI service; or a path to a CSV file for offline runs.
        file_count:   number of consecutive chronological parquet partitions (1..24).
        save:         write plots, processed CSV and SQLite DB to disk.
        inject_noise: DEMO ONLY - corrupt the raw data so cleaning has visible work to do.
        noise_level:  multiplier for the injected noise.
        make_figs:    build the matplotlib figures (the Streamlit app builds them
                      on demand instead, so it passes False).
    """

    # ========================================================
    # 1. EXTRACT
    # ========================================================

    if source is None:
        frame = load_from_api(file_count=file_count)
        batch = frame.attrs["batch"]
        extracted = extract_frame(frame, inject_noise=inject_noise, noise_level=noise_level)

        # The following partition is fetched only to label the final rows of
        # this batch correctly. It is excluded from cleaning outputs and EDA.
        trim_after = batch.get("end_timestamp")
        if trim_after and not batch.get("context_files"):
            # At the end of the complete source there is no following partition.
            # Exclude the final horizon because its future label is unknowable.
            trim_after = (
                pd.to_datetime(trim_after) - pd.Timedelta(minutes=HORIZON_MIN)
            ).isoformat()
        batch["analysis_end_timestamp"] = trim_after

        if trim_after:
            parsed_times = pd.to_datetime(extracted["timestamp"], errors="coerce")
            raw = extracted.loc[parsed_times <= pd.to_datetime(trim_after)].copy()
            raw = raw.reset_index(drop=True)
        else:
            raw = extracted.copy()
    else:
        batch = {"loaded": [], "all": []}
        raw = extract_csv(source, inject_noise=inject_noise, noise_level=noise_level)

    # ========================================================
    # 2. EDA BEFORE CLEANING
    # ========================================================

    before_figs = {}

    if make_figs:
        before_figs = {
            "missing_before": eda.plot_missing(
                raw, "Missing Values — BEFORE Cleaning",
                "missing_before" if save else None),
            "dist_before": eda.plot_distributions(
                raw, "Distributions — BEFORE Cleaning",
                "dist_before" if save else None),
            "box_before": eda.plot_boxplots(
                raw, "Boxplots — BEFORE Cleaning",
                "box_before" if save else None),
        }

    # ========================================================
    # 3. PYDANTIC VALIDATION OF THE INPUT (bad rows quarantined)
    # ========================================================

    validation_input = extracted if source is None else raw
    raw_valid, rejected_raw = validate_raw_dataframe(validation_input)

    # the file name was only needed for the quarantine table, not for the analysis
    raw_valid = raw_valid.drop(columns=[SOURCE_FILE_COL], errors="ignore")

    # ========================================================
    # 4. CLEANING
    # ========================================================

    clean, report = clean_data(
        raw_valid,
        trim_after=batch.get("analysis_end_timestamp") if source is None else None,
    )

    # ========================================================
    # 5. PYDANTIC VALIDATION OF THE CLEANED OUTPUT
    # ========================================================

    valid, rejected_clean = validate_dataframe(clean)

    rejected = combine_rejections(rejected_raw, rejected_clean)

    report["pydantic_rejected_rows"] = rejected.attrs["total_rejected"]
    report["rejected_at_input"] = rejected_raw.attrs.get("total_rejected", len(rejected_raw))
    report["rejected_after_cleaning"] = rejected_clean.attrs.get("total_rejected", len(rejected_clean))

    report["files_loaded"] = ", ".join(batch["loaded"])
    report["lookahead_context_files"] = ", ".join(batch.get("context_files", []))
    report["lookahead_context_rows_extracted"] = int(batch.get("context_rows_extracted", 0))

    # ========================================================
    # 6. FEATURE ENGINEERING
    # ========================================================

    final, scale_stats = engineer_features(valid)

    top_sensors = eda.top_correlated(final, 14)

    # ========================================================
    # 7. EDA AFTER CLEANING
    # ========================================================

    after_figs = {}

    if make_figs:
        correlation_columns = top_sensors + ["deviation_mean_abs", TARGET]

        after_figs = {
            "missing_after": eda.plot_missing(
                valid[SENSOR_COLS], "Missing Values — AFTER Cleaning",
                "missing_after" if save else None),
            "dist_after": eda.plot_distributions(
                valid, "Distributions — AFTER Cleaning",
                "dist_after" if save else None),
            "box_after": eda.plot_boxplots(
                valid, "Boxplots — AFTER Cleaning",
                "box_after" if save else None),
            "correlation": eda.plot_correlation(
                final, "Correlation Matrix", correlation_columns,
                "correlation_after" if save else None),
            "class_balance": eda.plot_class_balance(
                final, "class_balance" if save else None),
            "status_distribution": eda.plot_status_distribution(
                final, "status_distribution" if save else None),
        }

    # ========================================================
    # 8. LOAD
    # ========================================================

    if save:
        load_to_db(final)

    # ========================================================
    # 9. RETURN COMPLETE RESULT
    # ========================================================

    return {
        "raw": raw,
        "batch": batch,
        "clean": valid,
        "final": final,
        "report": report,
        "rejected": rejected,
        "scale_stats": scale_stats,
        "top_sensors": top_sensors,
        "figs": {**before_figs, **after_figs},
    }


if __name__ == "__main__":
    import json
    import matplotlib.pyplot as plt

    result = run_pipeline(save=True, inject_noise=True)

    print(json.dumps(
        {k: v for k, v in result["report"].items() if not isinstance(v, (dict, list))},
        indent=2,
        default=str,
    ))
    print("Plots saved to outputs/plots, data saved to data/")

    plt.close("all")