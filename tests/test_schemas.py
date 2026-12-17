from __future__ import annotations

import json
from pathlib import Path
import pandas as pd

from src.schema import validate_predictions, validate_results

ROOT=Path(__file__).resolve().parents[1]

def test_mock_artifacts():
    pred=pd.read_csv(ROOT/"artifacts"/"test_predictions.csv")
    validate_predictions(pred)
    result=json.loads((ROOT/"artifacts"/"experiment_results.json").read_text())
    validate_results(result)
