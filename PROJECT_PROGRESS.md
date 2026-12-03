# PumpSensor — Project Progress

_Last updated: 2026-12-03 · Phase 02, Step 2 (ML backend) implemented and tested on SYNTHETIC data only._

## 1. Status at a glance

| Area | Status | Evidence |
|---|---|---|
| Phase 01 ETL, validation, DB, Streamlit UI | Unchanged (byte-identical, except `config.py`, which only had an ML block appended) | md5 comparison against the uploaded files |
| Phase 02 data preparation (`src/ml/data.py`) | Implemented, tested | `tests/test_data.py` |
| Phase 02 preprocessing + `DeviationFeatures` transformer | Implemented, tested | `tests/test_transformers.py`, `tests/test_pipelines.py` |
| Models: LR, Decision Tree, Random Forest, Gradient Boosting (+ optional HistGB, Dummy baseline) | Implemented, each trained and scored at least once | `tests/test_search.py`, `tests/test_train_e2e.py` |
| CV + Grid/Randomized search | Implemented, tested | `tests/test_search.py` |
| Held-out test evaluation | Implemented, tested | `tests/test_evaluate.py`, `tests/test_train_e2e.py` |
| Joblib persistence + safe loading | Implemented, tested | `tests/test_persist_predict.py` |
| Prediction (single reading, CSV batch, CLI) | Implemented, tested | `tests/test_persist_predict.py` |
| Phase 01 ETL output -> ML | Tested with the real Phase-01 modules on synthetic raw data | `tests/test_phase01_integration.py` |
| **Run on the REAL Kaggle pump data** | **NOT DONE** (dataset was not available) | — |
| Streamlit UI integration | Not started (explicitly out of scope until the backend works) | — |
| Phase 03 (PyTorch / MLflow) | Not started (out of scope) | — |

**Test suite: 95 passed** (`python -m pytest -q`, ~45 s). Environment: Python 3.12.3, scikit-learn 1.9.1, pandas 3.0.6, numpy 2.5.4, pydantic 2.14.4. No other versions were tested.

## 2. IMPORTANT: no result in this file is a real pump result

All data used so far is synthetic (`tests/synthetic.py`): minute-level readings with an injected drift before each failure. The numbers in section 6 prove the plumbing works; they say **nothing** about how well the models predict failures of the real pump.

## 3. Phase 01 facts the ML code relies on (verified from source)

- Processed data: `data/processed/clean_features.csv` (written by `src/load.py`), ~112 columns: `timestamp`, 51 sensors (`sensor_15` is dead and dropped), `machine_status`, `breakdown_flag`, 4 point features, 2 rolling features, 51 `<sensor>_z` columns.
- Target `breakdown_flag` (early-warning mode): 1 if a BROKEN row occurs within the next 1440 min (BROKEN row included). 7 failure events in the real file.
- `RECOVERING` rows are excluded from modelling in early-warning mode (same as the Phase-01 baseline in `src/model.py`).
- The Streamlit app still uses the Phase-01 baseline (`src/model.py`: `train_risk_model`, `predict_risk`). Its bundle keys are read directly by `app.py`, so that module must stay as it is until the UI step.

## 4. Architecture (Phase 02)

```
src/ml/
  settings.py      TrainConfig dataclass (defaults from src/config.py ML_* constants)
  errors.py        DataValidationError, ModelArtifactError, PredictionInputError
  logging_utils.py get_logger / configure_logging
  data.py          load_processed, validate_frame, build_feature_spec, assert_no_leakage,
                   event_split_index, make_groups, prepare_split
  transformers.py  DeviationFeatures (healthy baseline learned in fit())
  pipelines.py     build_preprocessor / build_pipeline (ColumnTransformer + Pipeline)
  models.py        MODEL_REGISTRY, search spaces, BalancedGradientBoostingClassifier
  search.py        stride_subsample, build_cv_splits, run_search, out_of_fold_proba
  evaluate.py      compute_metrics, evaluate_pipeline, threshold_for_recall
  persist.py       save_artifact / load_artifact (joblib + JSON), to_jsonable
  predict.py       PumpFailurePredictor (predict_reading / predict_dataframe / predict_csv) + CLI
  train.py         train_and_evaluate + CLI
tests/             synthetic.py, conftest.py, test_*.py      pytest.ini (pythonpath = .)
```

Pipeline: `Pipeline[preprocess: ColumnTransformer[num: Imputer(median)->StandardScaler | dev: Imputer->DeviationFeatures->StandardScaler | cat: Imputer(most_frequent)->OneHotEncoder(ignore)], classifier]`. The `cat` branch is built only when categorical columns exist (none in the real data; tested with a synthetic categorical column).

### Design decisions (these were proposed in the audit; the user approved the architecture but did not answer the five questions individually, so the audit recommendations were used as defaults)

1. **Features**: raw 51 sensors + 4 deviation features computed *inside* the Pipeline. Phase-01 `*_z`, `deviation_*`, `n_*` columns are NOT inputs (they use full-dataset baseline statistics = mild leakage). Rolling features excluded (need history).
2. **Baseline for deviation features** = mean/std of training rows with target 0, learned in `fit()` so each CV fold uses its own training rows only (test: `test_pipeline_baseline_is_fitted_on_training_rows_only`).
3. **Split**: chronological, event-based (same rule as Phase-01 `src/model.py`, verified equal by test): last 30 % of failure events + everything after their warning-window start = test. Never shuffled.
4. **CV**: `StratifiedGroupKFold(shuffle=True, random_state=42)`; one group = one failure episode, so neighbouring near-identical minutes never straddle train/validation. Folds are computed once and shared by all models. Fold count is reduced automatically if the data cannot support it.
5. **Imbalance**: `class_weight="balanced"` (LR/DT/RF/HistGB); GB uses `BalancedGradientBoostingClassifier` (balanced sample weights computed per fit, i.e. per CV train fold).
6. **Selection metric**: mean CV PR-AUC (`average_precision`). Recall/precision/F1/ROC-AUC are also computed per candidate.
7. **Threshold**: highest-precision threshold on **out-of-fold TRAIN** predictions that reaches recall >= 0.90 (`ML_RECALL_TARGET`). Test set never influences it. Both the default 0.5 and this threshold are reported on test.
8. **Test set is used once** for the selected model (plus a Dummy prior baseline for reference). Other candidates are never scored on it (test: `test_only_selected_model_and_baseline_touch_the_test_set`).
9. **Speed**: search runs on every 5th train minute (`ML_SEARCH_STRIDE`), final model refit on ALL train rows. GB space includes `max_features` (46 s -> 7 s per fit on the search subset).
10. Saved artifact (`outputs/models/pump_failure_pipeline.joblib`) = fitted Pipeline + metadata; `model_metadata.json` and `evaluation_metrics.json` are written alongside for the dashboard.

## 5. How to run

```bash
pip install scikit-learn joblib pandas numpy pytest      # see requirements-ml.txt
python -m pytest -q                                      # 95 tests
python -m src.ml.train                                   # needs data/processed/clean_features.csv (Phase 01)
python -m src.ml.train --help                            # --models --n-iter --stride --n-jobs --cv-folds --recall-target --seed ...
python -m src.ml.predict --csv readings.csv --out predictions.csv
```

```python
from src.ml.predict import PumpFailurePredictor
p = PumpFailurePredictor.load()                          # outputs/models/pump_failure_pipeline.joblib
p.predict_reading({...51 sensor values...})              # {"failure_probability", "predicted_breakdown", "decision_threshold", "warnings"}
p.predict_csv("batch.csv", output_path="out.csv")
```

## 6. Actual results so far (SYNTHETIC data, 220,320 rows, 7 events, 24 h horizon, weak injected signal)

Sandbox: **1 CPU core** (your i5-10310U has 4 cores / 8 threads, so expect it to be faster). Same split as the real file would have: 156,808 train rows (5 events), 46,012 test rows (2 events).

| Run | Config | Result |
|---|---|---|
| A | LR+DT+RF, defaults (stride 5, n_iter 8) | 219 s total. Search: LR 6.5 s, DT 26 s, RF 178 s. CV PR-AUC: LR 0.192, DT 0.136, RF 0.184. Selected LR. Test ROC-AUC 0.745, PR-AUC 0.226 (base rate 0.063). At the recall-target threshold test recall was 0.898 (target 0.90), precision 0.086. |
| C | all four required models, stride 10, n_iter 3 | 83 s total. CV PR-AUC: LR 0.196, DT 0.132, RF 0.177, GB 0.182. Selected LR. Threshold 0.338 -> test recall **0.861** (below the 0.90 target), precision 0.092. |
| B (partial) | GB + HistGB, n_iter 4, stride 5 | Search ≈ 3 min, OOF threshold 25 s, final GB fit 85 s. **My 295 s tool limit killed it during test evaluation**, so no test metrics for this run. |

Full default (all 4 models, stride 5, n_iter 8) was **not run in one piece**; expect roughly: LR 7 s + DT 26 s + RF ~3 min + GB ~5-6 min search + refit ≈ 10-12 min on one core, less on your CPU.

Load + split of the 347 MB, 112-column CSV: 2.8 s, ~270 MB peak (only the needed columns are read).

## 7. Known issues / limitations (be aware before trusting results)

1. **Not run on real data.** First action on your machine: `python -m src.ml.train`.
2. **Very few failures**: the real file has 7 events -> ~5 train events (3 CV folds), 2 test events. Every metric is high-variance. A different seed or fold layout can change which model "wins".
3. **Threshold transfer is noisy**: the recall target is met on out-of-fold train predictions, but on test it landed at 0.898 and 0.861 (synthetic, runs A and C). The code logs a warning when test recall < target. Do not assume 0.90 recall in production.
4. CV scores come from the thinned (stride) train data; they are not directly comparable to test scores.
5. The saved model is fit on the **train period only** (test events are not in it). Refitting on train + test for deployment is a later decision (see next steps).
6. **Inference differences vs Phase 01**: sentinels (-999) and infinities become NaN and are imputed with training medians. The IQR outlier fence and time interpolation need history/status and are not applied to isolated readings.
7. `build_data_if_missing` (`--build-data`) is implemented but **has no test**.
8. **Windows untested** (sandbox is Linux). `resource`-based memory reporting is skipped there by design; paths use `pathlib`.
9. Library versions: only scikit-learn 1.9.1 / pandas 3.0.6 / numpy 2.5.4 / Python 3.12 were run. Artifacts warn (or fail with `strict_versions=True`) when the scikit-learn minor version differs on load. Code uses features from scikit-learn >= 1.2.
10. New files use LF line endings; the Phase-01 files use CRLF (`config.py` kept CRLF). Normalise with your editor/git if needed.
11. I did not see your repo root: if `src/__init__.py` or an existing pytest config / `requirements.txt` exists, merge `pytest.ini` and `requirements-ml.txt` accordingly.
12. Row-wise Pydantic validation is not repeated on load (Phase 01 already validated this file); `validate_frame` does vectorised checks (binary target, status values, timestamps, BROKEN rows labelled 1, no inf).
13. `joblib` artifacts are pickles: only load files you created.

## 8. Next steps

1. Put the real data in place (Kaggle `sensor.csv` -> `data/raw/`), run Phase 01 (`python -m src.pipeline`), then `python -m src.ml.train`. Review `outputs/models/evaluation_metrics.json` and `outputs/logs/ml_training.log`.
2. Decide: keep the 0.90 recall target, try stride 1 for the final comparison, add `hist_gradient_boosting` via `--models`.
3. Decide whether to refit the chosen model on train + test for deployment.
4. **Then** (separate step, needs your approval): wire Phase 02 into the Streamlit "Risk Inference" page and add a model-comparison view reading `evaluation_metrics.json`.
