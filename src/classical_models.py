from __future__ import annotations

import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression

FAMILIES = {
    "rf_full": "rf",
    "rf_4f": "rf",
    "lr_full": "lr",
    "lr_4f": "lr",
}

def build_model(family: str, seed: int):
    if family.startswith("rf"):
        return RandomForestClassifier(n_estimators=200, n_jobs=-1, random_state=seed)
    if family.startswith("lr"):
        return LogisticRegression(max_iter=2000, random_state=seed)
    raise ValueError(f"Unknown classical family: {family}")
