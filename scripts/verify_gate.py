from __future__ import annotations

import argparse
import json
from pathlib import Path
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]

def gate(hour):
    required={
        0:["requirements.txt","scripts/smoke_test_qiskit.py","scripts/fetch_data.py"],
        1:["src/config.py","src/schema.py","src/metrics.py","src/data_pipeline.py","src/classical_models.py",
           "data/processed/test_eval_500.csv","data/processed/val_300.csv","models/rf_full.joblib"],
        2:["src/qiskit_compat.py","src/quantum_models.py","src/run_experiments.py"],
        3:["src/inference.py","artifacts/test_predictions.csv","app.py"],
        4:["app.py","artifacts/scenarios.json"],
        5:["artifacts/experiment_results.json","app.py"],
        6:["README.md","artifacts/experiment_results.json","artifacts/test_predictions.csv","app.py"],
    }
    missing=[p for p in required.get(hour,[]) if not (ROOT/p).exists()]
    if missing:
        raise SystemExit(f"Gate {hour} FAILED; missing: {missing}")
    if hour>=3:
        pred=pd.read_csv(ROOT/"artifacts"/"test_predictions.csv")
        if len(pred)!=500:
            raise SystemExit("Gate failed: test_predictions.csv must have 500 rows")
    print(f"Gate {hour} PASSED")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--hour",type=int,required=True)
    args=parser.parse_args()
    gate(args.hour)
