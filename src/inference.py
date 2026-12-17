from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from .config import ROOT, MODELS, ARTIFACTS, COLUMNS_41, ATTACK_FAMILIES
from .data_pipeline import load_prepared, transform_raw
from .quantum_models import VQCInfer
from .schema import TEST_PRED_COLUMNS, validate_predictions

@dataclass
class Bundle:
    scaler4: dict
    preprocessor_full: object
    rf_full: object
    rf_4f: object
    lr_full: object
    lr_4f: object
    vqc: VQCInfer
    baseline: dict
    selected_features: list[str]

def load_bundle(models_dir: str = "models") -> Bundle:
    models_dir = Path(models_dir)
    if not models_dir.is_absolute():
        models_dir = ROOT / models_dir
    scaler_state = joblib.load(models_dir / "scaler4.joblib")
    pre = joblib.load(models_dir / "preprocessor_full.joblib")
    return Bundle(
        scaler4=scaler_state,
        preprocessor_full=pre,
        rf_full=joblib.load(models_dir / "rf_full.joblib"),
        rf_4f=joblib.load(models_dir / "rf_4f.joblib"),
        lr_full=joblib.load(models_dir / "lr_full.joblib"),
        lr_4f=joblib.load(models_dir / "lr_4f.joblib"),
        vqc=VQCInfer(str(models_dir / "vqc_zz_linear_n300_s0")),
        baseline=joblib.load(models_dir / "baseline_stats.json"),
        selected_features=scaler_state["selected_features"],
    )

def explain_record(row: pd.Series, bundle: Bundle) -> dict:
    features = []
    for i, name in enumerate(bundle.selected_features, 1):
        raw_key = f"feat_{i}"
        z_key = f"feat_{i}_z"
        raw = float(row.get(raw_key, 0))
        z = float(row.get(z_key, 0))
        direction = "up" if z >= 0 else "down"
        features.append({"name": name, "raw_post_log1p": raw, "z_score": z, "direction": direction})
    largest = max(features, key=lambda f: abs(f["z_score"]), default={"name":"","z_score":0})
    rf_label = "ATTACK" if row["rf_full_pred"] == 1 else "NORMAL"
    vqc_label = "ATTACK" if row["vqc_pred"] == 1 else "NORMAL"
    sentence = (
        f"RF (full features) says {rf_label} (p={row['rf_full_proba']:.2f}); "
        f"VQC (4 features) says {vqc_label} (p={row['vqc_proba']:.2f}). "
        f"Largest deviation: `{largest['name']}` {largest['z_score']:+.1f} sigma."
    )
    if "attack_name" in row and pd.notna(row["attack_name"]):
        ground = "ATTACK" if row["y_true"] == 1 else "NORMAL"
        rf_right = bool(row["rf_full_correct"])
        sentence += f" Ground truth: {ground} ({row['attack_name']}/{row['attack_family']})"
        sentence += " -> RF correct." if rf_right else " -> RF incorrect."
    return {"features": features, "sentence": sentence}

def predict_frame(df_raw41: pd.DataFrame, bundle: Bundle, thr_vqc: float = 0.5) -> pd.DataFrame:
    X4, Xfull = transform_raw(df_raw41, str(ROOT / "models"))
    rf_full = bundle.rf_full.predict(Xfull)
    rf_full_p = bundle.rf_full.predict_proba(Xfull)[:, 1]
    rf_4f = bundle.rf_4f.predict(X4)
    rf_4f_p = bundle.rf_4f.predict_proba(X4)[:, 1]
    lr_full = bundle.lr_full.predict(Xfull)
    lr_full_p = bundle.lr_full.predict_proba(Xfull)[:, 1]
    lr_4f = bundle.lr_4f.predict(X4)
    lr_4f_p = bundle.lr_4f.predict_proba(X4)[:, 1]
    vqc_p = bundle.vqc.predict_proba_attack(X4)
    vqc = (vqc_p >= thr_vqc).astype(int)

    post_log = np.log1p(df_raw41[bundle.selected_features].clip(lower=0).to_numpy())
    z = np.empty_like(post_log, dtype=float)
    for j, name in enumerate(bundle.selected_features):
        b = bundle.baseline[name]
        z[:, j] = (post_log[:, j] - b["mean"]) / b["std"]
    mean_abs_z = np.mean(np.abs(z), axis=1)

    n = len(df_raw41)
    disagreement = rf_full != vqc
    d_type = np.full(n, "none", dtype=object)
    d_type[(rf_full == 1) & (vqc == 0)] = "rf_attack_vqc_normal"
    d_type[(rf_full == 0) & (vqc == 1)] = "rf_normal_vqc_attack"

    df = pd.DataFrame({
        "record_id": [f"U{i:06d}" for i in range(n)],
        "y_true": np.nan,
        "attack_name": "",
        "attack_family": "",
        "attack_seen_in_train": np.nan,
        "rf_full_pred": rf_full, "rf_4f_pred": rf_4f, "lr_full_pred": lr_full, "lr_4f_pred": lr_4f,
        "vqc_pred": vqc,
        "rf_full_proba": rf_full_p, "rf_4f_proba": rf_4f_p,
        "lr_full_proba": lr_full_p, "lr_4f_proba": lr_4f_p, "vqc_proba": vqc_p,
        "disagreement": disagreement,
        "disagreement_type": d_type,
        "disagree_rf4f_vqc": rf_4f != vqc,
        "disagree_rf_lr": rf_full != lr_full,
        "rf_full_correct": np.nan, "vqc_correct": np.nan,
        "mean_abs_z": mean_abs_z,
    })
    for i in range(4):
        df[f"feat_{i+1}"] = post_log[:, i]
        df[f"feat_{i+1}_z"] = z[:, i]
    df["priority"] = 0.6 * np.abs(rf_full_p - vqc_p) + 0.4 * np.clip(mean_abs_z / 3, 0, 1)
    df["rank"] = df.sort_values(["priority","record_id"], ascending=[False,True]).reset_index().index + 1
    df = df.sort_values("rank").reset_index(drop=True)
    return df[TEST_PRED_COLUMNS]

def rank_for_review(df_pred: pd.DataFrame) -> pd.DataFrame:
    return df_pred.sort_values("rank").reset_index(drop=True)

def build_predictions():
    bundle = load_bundle()
    prepared = load_prepared()
    meta = prepared.test_meta
    df_raw = meta[COLUMNS_41].copy()
    pred = predict_frame(df_raw, bundle)
    pred["record_id"] = meta["record_id"].to_numpy()
    pred["y_true"] = prepared.y_test
    pred["attack_name"] = meta["attack_name"].to_numpy()
    pred["attack_family"] = meta["attack_family"].to_numpy()
    pred["attack_seen_in_train"] = meta["attack_seen_in_train"].to_numpy()
    pred["rf_full_correct"] = pred["rf_full_pred"].to_numpy() == prepared.y_test
    pred["vqc_correct"] = pred["vqc_pred"].to_numpy() == prepared.y_test
    pred = pred.sort_values("rank").reset_index(drop=True)
    pred["rank"] = np.arange(1, len(pred)+1)
    pred["disagreement"] = pred["disagreement"].astype(bool)
    pred["attack_seen_in_train"] = pred["attack_seen_in_train"].astype(bool)
    pred["disagree_rf4f_vqc"] = pred["disagree_rf4f_vqc"].astype(bool)
    pred["disagree_rf_lr"] = pred["disagree_rf_lr"].astype(bool)
    pred["rf_full_correct"] = pred["rf_full_correct"].astype(bool)
    pred["vqc_correct"] = pred["vqc_correct"].astype(bool)
    validate_predictions(pred)
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    pred.to_csv(ARTIFACTS / "test_predictions.csv", index=False)
    print(f"Wrote {len(pred)} test predictions")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--build-predictions", action="store_true")
    args = parser.parse_args()
    if args.build_predictions:
        build_predictions()
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
