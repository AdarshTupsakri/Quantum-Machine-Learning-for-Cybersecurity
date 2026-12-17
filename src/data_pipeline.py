from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.feature_selection import mutual_info_classif
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import MinMaxScaler, StandardScaler, OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression

from .config import *

@dataclass
class Prepared:
    selected_features: list[str]
    mi_scores: dict[str, float]
    X4_train: dict
    y_train: dict
    Xfull_train: dict
    X4_val: np.ndarray
    y_val: np.ndarray
    Xfull_val: object
    X4_test: np.ndarray
    y_test: np.ndarray
    Xfull_test: object
    test_meta: pd.DataFrame

def _read(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, header=None)
    if df.shape[1] != 43:
        raise ValueError(f"{path} has {df.shape[1]} columns, expected 43")
    df.columns = COLUMNS_43
    return df

def prepare(force: bool = False) -> Prepared:
    DATA_PROCESSED.mkdir(parents=True, exist_ok=True)
    MODELS.mkdir(parents=True, exist_ok=True)
    prep_path = DATA_PROCESSED / "prepared.joblib"
    if prep_path.exists() and not force:
        return load_prepared()

    train = _read(DATA_RAW / "KDDTrain+.txt")
    test = _read(DATA_RAW / "KDDTest+.txt")
    train["label"] = (train["attack_name"] != "normal").astype(int)
    test["label"] = (test["attack_name"] != "normal").astype(int)

    train_idx, val_idx = train_test_split(np.arange(len(train)), train_size=len(train)-300,
                                          test_size=300, stratify=train["label"], random_state=VAL_SEED)
    train_pool = train.iloc[train_idx].copy()
    val = train.iloc[val_idx].copy()

    test_sample, _ = train_test_split(np.arange(len(test)), train_size=500,
                                      stratify=test["label"], random_state=TEST_SEED)
    test_eval = test.iloc[test_sample].copy()
    test_eval["record_id"] = [f"T{i:06d}" for i in test_sample]

    raw_seen = set(train["attack_name"])
    test_eval["attack_seen_in_train"] = test_eval["attack_name"].apply(
        lambda x: x == "normal" or x in raw_seen
    )
    test_eval["attack_family"] = test_eval["attack_name"].map(ATTACK_FAMILIES).fillna("other")

    log_cols = [c for c in NUMERIC if float(train_pool[c].skew()) > 5]
    if not log_cols:
        log_cols = ["duration", "src_bytes", "dst_bytes", "count"]

    pool_numeric = train_pool[NUMERIC].copy()
    pool_numeric[log_cols] = np.log1p(pool_numeric[log_cols].clip(lower=0))
    y_pool = train_pool["label"].to_numpy()
    mi = mutual_info_classif(pool_numeric, y_pool, random_state=42)
    mi_scores = dict(sorted(zip(NUMERIC, mi), key=lambda x: x[1], reverse=True))

    selected = []
    for candidate, _ in mi_scores.items():
        if len(selected) == 4:
            break
        if not selected:
            selected.append(candidate)
            continue
        correlations = [abs(pool_numeric[[candidate, old]].corr(method="spearman").iloc[0,1]) for old in selected]
        if all(c < MI_REDUNDANCY_THRESHOLD for c in correlations):
            selected.append(candidate)
    if len(selected) < 4:
        for candidate in mi_scores:
            if candidate not in selected:
                selected.append(candidate)
            if len(selected) == 4:
                break

    selected_winsor = {}
    Xpool4 = train_pool[selected].copy()
    Xpool4 = Xpool4.clip(lower=0)
    Xpool4 = np.log1p(Xpool4)
    for c in selected:
        lo, hi = train_pool[c].clip(lower=0).quantile([0.005, 0.995])
        selected_winsor[c] = (float(lo), float(hi))
    Xpool4 = np.column_stack([
        np.clip(Xpool4[c].clip(lower=selected_winsor[c][0], upper=selected_winsor[c][1]), 0, np.inf)
        for c in selected
    ])
    scaler4 = MinMaxScaler(feature_range=(0, np.pi))
    scaler4.fit(Xpool4)
    joblib.dump({
        "selected_features": selected,
        "log_cols": log_cols,
        "winsor": selected_winsor,
        "scaler": scaler4,
    }, MODELS / "scaler4.joblib")

    preprocessor_full = ColumnTransformer([
        ("numeric", Pipeline([("scale", StandardScaler())]), NUMERIC),
        ("categorical", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL),
    ])
    Xfull_pool = train_pool[NUMERIC + CATEGORICAL]
    preprocessor_full.fit(Xfull_pool)
    joblib.dump(preprocessor_full, MODELS / "preprocessor_full.joblib")

    baseline = {}
    normal_pool = train_pool[train_pool["label"] == 0]
    for c in selected:
        vals = np.log1p(normal_pool[c].clip(lower=0))
        baseline[c] = {"mean": float(vals.mean()), "std": float(vals.std() or 1.0),
                       "min": float(vals.min()), "max": float(vals.max())}
    joblib.dump(baseline, MODELS / "baseline_stats.json")

    def transform4(df):
        x = df[selected].clip(lower=0).copy()
        x = np.log1p(x)
        for c in selected:
            lo, hi = selected_winsor[c]
            x[c] = x[c].clip(lo, hi)
        return np.clip(scaler4.transform(x.to_numpy()), 0, np.pi)

    full_transform = lambda df: preprocessor_full.transform(df[NUMERIC + CATEGORICAL])
    X4_val, y_val = transform4(val), val["label"].to_numpy()
    Xfull_val = full_transform(val)
    X4_test, y_test = transform4(test_eval), test_eval["label"].to_numpy()
    Xfull_test = full_transform(test_eval)

    splits = {"val_indices": val_idx.tolist(), "test_indices": test_sample.tolist(),
              "train_indices": train_idx.tolist(), "subsets": {}}
    X4_train, y_train, Xfull_train = {}, {}, {}
    pool_label = train_pool["label"].to_numpy()
    for seed in SEEDS:
        subset300_idx, _ = train_test_split(
            np.arange(len(train_pool)), train_size=300,
            stratify=pool_label, random_state=seed
        )
        for N in N_SWEEP:
            if N == 300:
                subset_idx = subset300_idx
            else:
                subset_idx = subset300_idx[:N]
            subset_idx = np.asarray(subset_idx)
            subset = train_pool.iloc[subset_idx]
            key = (seed, N)
            X4_train[key] = transform4(subset)
            y_train[key] = subset["label"].to_numpy()
            Xfull_train[key] = full_transform(subset)
            splits["subsets"][f"{seed}_{N}"] = train_pool.index[subset_idx].tolist()

    (DATA_PROCESSED / "splits.json").write_text(json.dumps(splits), encoding="utf-8")
    pd.DataFrame(test_eval[COLUMNS_43]).to_csv(DATA_PROCESSED / "test_eval_500.csv", index=False)
    val.to_csv(DATA_PROCESSED / "val_300.csv", index=False)

    prepared = Prepared(
        selected_features=selected, mi_scores={k: float(v) for k,v in mi_scores.items()},
        X4_train=X4_train, y_train=y_train, Xfull_train=Xfull_train,
        X4_val=X4_val, y_val=y_val, Xfull_val=Xfull_val,
        X4_test=X4_test, y_test=y_test, Xfull_test=Xfull_test,
        test_meta=test_eval[["record_id","attack_name","attack_family","attack_seen_in_train"] + COLUMNS_41].copy(),
    )
    joblib.dump({
        "selected_features": selected, "mi_scores": prepared.mi_scores,
        "X4_train": X4_train, "y_train": y_train, "Xfull_train": Xfull_train,
        "X4_val": X4_val, "y_val": y_val, "Xfull_val": Xfull_val,
        "X4_test": X4_test, "y_test": y_test, "Xfull_test": Xfull_test,
        "test_meta": prepared.test_meta,
    }, prep_path)
    return prepared

def load_prepared() -> Prepared:
    d = joblib.load(DATA_PROCESSED / "prepared.joblib")
    return Prepared(
        selected_features=d["selected_features"], mi_scores=d["mi_scores"],
        X4_train=d["X4_train"], y_train=d["y_train"], Xfull_train=d["Xfull_train"],
        X4_val=d["X4_val"], y_val=d["y_val"], Xfull_val=d["Xfull_val"],
        X4_test=d["X4_test"], y_test=d["y_test"], Xfull_test=d["Xfull_test"],
        test_meta=d["test_meta"],
    )

def transform_raw(df_raw41: pd.DataFrame, models_dir: str = "models"):
    models_dir = Path(models_dir)
    if len(df_raw41.columns) == 43:
        df_raw41 = df_raw41[COLUMNS_41]
    if set(df_raw41.columns) == set(range(43)):
        df_raw41 = df_raw41.copy()
        df_raw41.columns = COLUMNS_43 if len(df_raw41.columns) == 43 else COLUMNS_41
    df_raw41 = df_raw41.copy()
    if "attack_name" in df_raw41:
        df_raw41 = df_raw41[COLUMNS_41]
    state = joblib.load(models_dir / "scaler4.joblib")
    pre = joblib.load(models_dir / "preprocessor_full.joblib")
    x = df_raw41[state["selected_features"]].clip(lower=0).copy()
    x = np.log1p(x)
    for c in state["selected_features"]:
        lo, hi = state["winsor"][c]
        x[c] = x[c].clip(lo, hi)
    x4 = np.clip(state["scaler"].transform(x.to_numpy()), 0, np.pi)
    xfull = pre.transform(df_raw41[NUMERIC + CATEGORICAL])
    return x4, xfull

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--prepare", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    if args.prepare:
        p = prepare(args.force)
        print(f"Prepared data: 4 features = {p.selected_features}")
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
