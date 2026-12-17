from __future__ import annotations

import json
from pathlib import Path
import pandas as pd

TEST_PRED_COLUMNS = [
    "record_id","y_true","attack_name","attack_family","attack_seen_in_train",
    "feat_1","feat_2","feat_3","feat_4","feat_1_z","feat_2_z","feat_3_z","feat_4_z",
    "mean_abs_z","rf_full_pred","rf_4f_pred","lr_full_pred","lr_4f_pred","vqc_pred",
    "rf_full_proba","rf_4f_proba","lr_full_proba","lr_4f_proba","vqc_proba",
    "disagreement","disagreement_type","disagree_rf4f_vqc","disagree_rf_lr",
    "rf_full_correct","vqc_correct","priority","rank",
]

def validate_predictions(df: pd.DataFrame) -> None:
    missing = [c for c in TEST_PRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"Missing prediction columns: {missing}")
    if df.empty:
        raise ValueError("Prediction table is empty")

def validate_results(d: dict) -> None:
    required = {"schema_version","environment","data","runs","aggregates","primary_run_ids"}
    missing = required - d.keys()
    if missing:
        raise ValueError(f"Missing experiment result keys: {sorted(missing)}")
