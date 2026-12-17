# Q-Sentinel

Q-Sentinel is an analyst-facing hybrid quantum-classical intrusion investigation dashboard built for SYNTA[X] Hackathon, PS 2.2.

**Team A Square · PS_ID 2.2**

## How it works
Data is prepared with leakage-free train/validation/test splits, then represented by four selected NSL-KDD features.
Random Forest and Logistic Regression baselines operate on full and 4-feature views.
A 4-qubit ZZ-linear VQC provides a complementary prediction for analyst review.
The Investigation Queue prioritizes records where the primary RF and VQC disagree.
The Streamlit dashboard renders test-batch predictions instantly and supports capped live uploads.

## Quickstart

```powershell
python -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
python -m pip install -r requirements.txt
python scripts/fetch_data.py
python -m src.data_pipeline --prepare
python -m src.run_experiments --stage all --maxiter 100
python -m src.inference --build-predictions
streamlit run app.py
```

## Judge demo

- Tab 1: test-batch queue, filters, scenario inspector, and live model explanations
- Tab 2: primary classical and quantum benchmark comparison
- Tab 3: circuit, entanglement ablation, learning curve, cost, triage, and loss curve

## Data source

The project uses NSL-KDD when available and regenerates a clearly marked schema-compatible synthetic fallback if the mirrors fail. Synthetic data is not valid for research claims.

## Limitations

The experiment uses a noiseless simulator, four features, limited training subsets, and a 500-row test sample. Results show complementary behavior, not quantum advantage.

Author: Adarsh Tupsakri
