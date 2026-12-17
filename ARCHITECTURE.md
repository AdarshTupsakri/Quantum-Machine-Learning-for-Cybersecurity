# Q-SENTINEL — ARCHITECTURE.md

Hybrid Quantum-Classical Intrusion Intelligence Platform · SYNTA[X] Hackathon PS 2.2 · Solo build, 6 h coding + 2 h polish
**WORKFLOW (v2.5): the user works in VS Code + PowerShell on Windows. Antigravity is NOT available. Any reference to "the coding agent" means whichever assistant or person is writing code in VS Code. See §18.**
**§17 (GitHub) governs all git operations. Organizer rules: fresh PUBLIC repo created after kickoff (no fork, no reused codebase); commit #1 = initial setup/scaffolding; commit #2 = `TEAM.md` containing exact Team Name `A Square` and `PS_ID: 2.2`. Push after every gate.**
**v2 — LIVE-EVENT UPDATE.** The clock is running and Hour 0 pre-flight was NOT done beforehand. Where §1.5 and §13A conflict with older sections, **§1.5 and §13A win.** Priority tiers (P0/P1/P2) in §1.5 decide what gets built when time is short.

> **READ THIS FIRST (AI coding agent):** This file is the single source of truth. Do not invent APIs. Do not change schemas in §10 without updating this file. Do not train anything inside `app.py`. When a Qiskit import fails, fix it in `src/qiskit_compat.py` only, never scatter version hacks.

---

## 0. Agent operating rules

1. **Order of work is §13.** Do not start a later hour's task before the previous hour's gate passes (`python scripts/verify_gate.py --hour N`).
2. **Training is offline only.** `app.py` imports `src/inference.py` and reads `artifacts/` and `models/`. It never imports `quantum_models.train_*` and never calls `.fit()`.
3. **The test set is final-evaluation only.** `KDDTest+` rows are never used for feature selection, scaling, hyperparameters, seed selection, or model choice. All tuning uses `data/processed/val_300.csv` (carved from `KDDTrain+`).
4. **Pre-registered primary model:** `vqc_zz_linear_n300_s0` (seed 0). Never choose the "primary" model by test score.
5. **Every long job is resumable and writes per-run JSON** to `artifacts/runs/`. A crash must never cost more than one run.
6. **UI must work with partial results** (missing runs render as "pending", not exceptions). Build the UI against `scripts/make_mock_artifacts.py` output first.
7. **Claims policy:** the product never says "quantum advantage". Allowed language: "complementary behavior", "disagreement signal", "under limited data", "on a noiseless simulator". Every results page shows the caveat banner in §11.

---

## 1. Mission and research framing

**Product:** an analyst-facing threat investigation dashboard (Investigation Queue driven by model disagreement) backed by a controlled quantum-vs-classical experiment.

**Research question:** Can a 4-qubit VQC provide useful *complementary* behavior in intrusion detection when training data is limited, and how do feature-map entanglement and circuit configuration affect performance and cost?

**Testable hypotheses (each gets a number in the results, pass or fail):**

ID | Hypothesis | Measured by

H1 | VQC with entangling feature map ≥ VQC with product-state feature map | Exp A: Macro-F1 and Attack Recall, mean ± std over seeds

H2 | VQC degrades more gracefully than RF/LR at N=50 | Exp B: learning curve, same 4 features

H3 | RF-vs-VQC disagreement surfaces RF errors better than cheap classical triage at **equal analyst workload** | Exp D: workload-matched triage comparison

H4 | Cost of quantum is quantified, not hidden | Exp C

**Null results are shippable.** "VQC does not beat RF-4f at any N, and disagreement triage is no better than RF low-confidence triage" is a valid, defensible finding. Build the report to display it honestly.

---

## 1.5 Judging rubric mapping and scope tiers (v2)

The organizers' stated expectations: (1) working prototype, (2) clear approach, (3) at least one meaningful feature, (4) testing on realistic sample data/scenarios, (5) clear explanation. PS 2.2 asks for: analyse traffic / user behaviour / system activity; classify with quantum feature mapping + variational classifiers, including **previously unseen threats**; compare accuracy with conventional ML.

Rubric / PS requirement | Where it is satisfied | Tier

Working prototype | `app.py` Tab 1 (queue + inspector) + Tab 2 (benchmarks) | P0

Quantum feature mapping + variational classifier | `ZZFeatureMap` + `RealAmplitudes` VQC (§7.2) | P0

Compare with conventional ML | RF(full), RF(4f), LR(full), LR(4f) vs VQC, same test set (§7.1, Tab 2) | P0

Previously unseen threats | `attack_seen_in_train` column + seen/unseen attack recall per model (§10) | P0

User behaviour / system activity | NSL-KDD includes host and session features (`logged_in`, `num_failed_logins`, `root_shell`, `su_attempted`, `num_compromised`, `is_guest_login`) used by the full-feature models; the 4-qubit VQC uses network-level features only. State this openly in the UI caption. | P0

Realistic sample data / scenarios | `scripts/pick_scenarios.py` → `artifacts/scenarios.json` + `data/samples/sample_traffic.csv` (§16.1) | P0

Clear explanation | one-page "How it works" strip in Tab 1 + slide deck (§16.2) | P0

Entanglement ablation (Exp A), learning curve (Exp B) | Tab 3 | P1

Disagreement triage test (Exp D) | Tab 3 panel, only `rf_low_confidence_k` and `rf_vs_lr` controls required | P1

Extra seeds, loss curves, cost deep-dive, CSV upload, no-CX ansatz variant |  | P2

**Rule:** do not start any P1 item until every P0 item has passed its gate. Do not start a P2 item until the P0 demo path has been cold-start tested once.

---

## 2. Hard constraints

- Single CPU laptop, Qiskit statevector simulation, 4 qubits (16 amplitudes).
- **No live training during demo.** Dashboard inference-only; single record < 2 s; uploaded CSV capped at 500 rows with a progress bar.
- Training subsets: **N ∈ {50, 150, 300}**, stratified by label, **nested per seed** (the 50 ⊂ 150 ⊂ 300 within a seed, so the learning curve isolates sample size).
- Test: **N = 500** stratified by label from `KDDTest+`, fixed seed 1234, saved once to `data/processed/test_eval_500.csv`, never regenerated after Hour 1.
- Validation: **N = 300** stratified from `KDDTrain+`, disjoint from every training subset, saved to `data/processed/val_300.csv`.
- Seeds: `[0, 1, 2]` for N=50 and N=150; `[0, 1, 2]` for N=300 if time budget allows (see §8.5 — seed 0 first).

---

## 3. Directory tree

```
q-sentinel/
├── ARCHITECTURE.md
├── requirements.txt
├── TEAM.md                         # organizer-mandated: exact Team Name + PS_ID (commit #2, §17.2)
├── README.md                       # judge-facing: what it is, quickstart, results, limitations (§17.4)
├── .gitignore                      # §17.3
├── app.py                          # Streamlit dashboard (inference + rendering only)
├── .streamlit/
│   └── config.toml                 # dark theme
├── data/
│   ├── raw/                        # KDDTrain+.txt, KDDTest+.txt, DATA_SOURCE.txt
│   └── processed/                  # prepared.joblib, splits.json, test_eval_500.csv, val_300.csv
├── models/                         # *.joblib, vqc_*/weights.npy + config.json, baseline_stats.json
├── artifacts/
│   ├── runs/                       # one JSON per run: {run_id}.json  (resumable unit)
│   ├── experiment_results.json     # merged by run_experiments --stage merge
│   ├── test_predictions.csv        # built by inference --build-predictions
│   ├── scenarios.json              # 3 scripted demo cases (§16.1)
│   ├── circuit_zz_linear.png
│   ├── circuit_z_none.png
│   └── circuit_zz_linear.txt       # text fallback if matplotlib drawing fails
├── scripts/
│   ├── fetch_data.py               # download with mirrors → fallback synthetic
│   ├── make_synthetic_nslkdd.py    # schema-compatible synthetic data (clearly flagged)
│   ├── smoke_test_qiskit.py        # import + 5-sample VQC fit + timing calibration
│   ├── make_mock_artifacts.py      # fake-but-schema-valid artifacts for UI development
│   ├── pick_scenarios.py           # deterministic demo-scenario picker → artifacts/scenarios.json + data/samples/sample_traffic.csv
│   └── verify_gate.py              # --hour 0..6 gate checks
├── src/
│   ├── __init__.py
│   ├── config.py                   # all constants (paths, seeds, N sweep, columns)
│   ├── schema.py                   # column names + JSON schema validators
│   ├── qiskit_compat.py            # ONLY place that touches qiskit version differences
│   ├── data_pipeline.py
│   ├── classical_models.py
│   ├── quantum_models.py           # build + train + VQCInfer (exact statevector inference)
│   ├── metrics.py
│   ├── run_experiments.py
│   └── inference.py
└── tests/
    └── test_schemas.py
```

---

## 4. Pre-flight and dependency pinning (do this TONIGHT, off the clock, ≤ 30 min)

Qiskit's ecosystem moves fast and `qiskit-machine-learning` lags `qiskit`. Version mismatch is the single most likely way to lose hour 2. Do not discover it at 9 AM.

```
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -U pip
pip install "qiskit>=1.2" qiskit-aer qiskit-machine-learning scikit-learn pandas numpy joblib plotly streamlit matplotlib pylatexenc requests
pip freeze > requirements.txt
python scripts/smoke_test_qiskit.py
python scripts/fetch_data.py
```

**Resolution rule:** if `smoke_test_qiskit.py` fails on pip's default resolution, pin the pair that works and freeze it:

- Try `qiskit-machine-learning` latest + whatever `qiskit` it pulls (let pip resolve both together; do not pre-pin qiskit).
- If that fails, fall back to `pip install "qiskit>=1.2,<2" "qiskit-machine-learning>=0.8,<0.9"`.

Whichever pair passes the smoke test is the one that goes into `requirements.txt`. Record versions in `artifacts/experiment_results.json → environment`.

---

## 5. Qiskit compatibility layer (`src/qiskit_compat.py`) — authoritative signatures

All other modules import circuit/sampler/optimizer constructors **from here only**.

```
# src/qiskit_compat.py
from __future__ import annotations
import warnings
import numpy as np
import qiskit
from qiskit import QuantumCircuit, transpile
from qiskit.quantum_info import Statevector

# --- Circuit builders: prefer function forms (Qiskit >=2.1), fall back to classes (1.x, early 2.x) ---
def build_feature_map(kind: str, n: int = 4, reps: int = 1, entanglement: str = "linear") -> QuantumCircuit:
    """kind in {'zz', 'z'}. Returns a QuantumCircuit with parameters named x[0..n-1]."""
    try:
        from qiskit.circuit.library import zz_feature_map, z_feature_map
        if kind == "zz":
            return zz_feature_map(feature_dimension=n, reps=reps, entanglement=entanglement)
        return z_feature_map(feature_dimension=n, reps=reps)
    except ImportError:
        from qiskit.circuit.library import ZZFeatureMap, ZFeatureMap
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            if kind == "zz":
                return ZZFeatureMap(feature_dimension=n, reps=reps, entanglement=entanglement)
            return ZFeatureMap(feature_dimension=n, reps=reps)

def build_ansatz(n: int = 4, reps: int = 1, entanglement: str = "reverse_linear") -> QuantumCircuit:
    """RealAmplitudes: n*(reps+1) trainable params (=8 for n=4, reps=1)."""
    try:
        from qiskit.circuit.library import real_amplitudes
        return real_amplitudes(num_qubits=n, reps=reps, entanglement=entanglement)
    except ImportError:
        from qiskit.circuit.library import RealAmplitudes
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            return RealAmplitudes(num_qubits=n, reps=reps, entanglement=entanglement)

# --- Sampler: V1 exact (Qiskit 1.x) preferred; V2 StatevectorSampler (shot-based) otherwise ---
def build_sampler(seed: int = 0, shots: int = 4096):
    """Returns (sampler, mode). mode in {'v1_exact', 'v2_shots'}.
    NOTE: StatevectorSampler (V2) SAMPLES `shots` shots => shot noise in the loss.
    With shot noise prefer SPSA; COBYLA can stall. Record `mode` and `shots` in artifacts."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            from qiskit.primitives import Sampler          # V1, exact probabilities, removed in Qiskit 2.x
            return Sampler(), "v1_exact"
    except ImportError:
        from qiskit.primitives import StatevectorSampler   # V2
        return StatevectorSampler(default_shots=shots, seed=seed), "v2_shots"

# --- ML pieces ---
from qiskit_machine_learning.algorithms.classifiers import VQC
from qiskit_machine_learning.optimizers import COBYLA, SPSA
from qiskit_machine_learning.utils import algorithm_globals   # algorithm_globals.random_seed = seed

def build_vqc(feature_map, ansatz, optimizer, sampler, initial_point=None, callback=None) -> VQC:
    return VQC(sampler=sampler, feature_map=feature_map, ansatz=ansatz,
               optimizer=optimizer, initial_point=initial_point, callback=callback)

# --- Cost accounting ---
BASIS = ["h", "p", "rz", "ry", "cx"]
def circuit_cost(fm: QuantumCircuit, ansatz: QuantumCircuit) -> dict:
    full = fm.compose(ansatz)
    t = transpile(full, basis_gates=BASIS, optimization_level=0)
    return {"num_qubits": full.num_qubits, "depth": t.depth(), "size": t.size(),
            "count_ops": {k: int(v) for k, v in t.count_ops().items()},
            "n_feature_params": len(fm.parameters), "n_trainable_params": len(ansatz.parameters)}
```

**Forbidden (do not write these):** `from qiskit.utils import algorithm_globals`, `from qiskit.algorithms...`, `from qiskit import Aer`, `Aer.get_backend(...)`, `execute(...)`, `qiskit.opflow`, `QuantumInstance`.

### 5.1 Exact-statevector inference (`VQCInfer`, in `quantum_models.py`)

Reason: avoids `dill`-pickle fragility and primitives-version issues at demo time, and is fast.

VQC (2 classes) uses one-hot output with interpret `x % 2` over basis-state integers. Qiskit is little-endian, so `x % 2` is qubit 0's value. Class-1 (attack) probability = sum of |amplitude|² over basis states with odd index.

```
class VQCInfer:
    def __init__(self, models_dir: str):  # loads config.json + weights.npy, rebuilds circuits via qiskit_compat
        ...
        self.circ = self.fm.compose(self.ansatz).decompose(reps=3)   # decompose ONCE
        self.fparams, self.wparams = list(self.fm.parameters), list(self.ansatz.parameters)
    def predict_proba_attack(self, X: np.ndarray) -> np.ndarray:    # X shape (n,4) in [0, pi]
        out = np.empty(len(X))
        for i, x in enumerate(X):
            bind = dict(zip(self.fparams, x)) | dict(zip(self.wparams, self.weights))
            p = Statevector(self.circ.assign_parameters(bind)).probabilities()
            out[i] = p[1::2].sum()
        return out
    def predict(self, X, thr=0.5): return (self.predict_proba_attack(X) >= thr).astype(int)
```

Save format per VQC model dir `models/vqc_{variant}_n{N}_s{seed}/`: `weights.npy`, `config.json` (`feature_map`, `reps`, `entanglement`, `ansatz_reps`, `selected_features`, `optimizer`, `maxiter`, `sampler_mode`), and `model.model` (`clf.save(...)`, best-effort; wrap in try/except, never load it in the app).

**Verification (Gate 2):** `VQCInfer.predict` vs `clf.predict` on 50 val samples must agree ≥ 95 % (exact vs shot-based sampler can differ on borderline points; if mode is `v1_exact`, ≥ 99 %). If class order is flipped, fix the mapping in one place and re-run the gate.

---

## 6. Module 1 — Leakage-free data pipeline (`src/data_pipeline.py`)

### 6.1 Raw schema (43 columns, no header)

`COLUMNS_41 = [duration, protocol_type, service, flag, src_bytes, dst_bytes, land, wrong_fragment, urgent, hot, num_failed_logins, logged_in, num_compromised, root_shell, su_attempted, num_root, num_file_creations, num_shells, num_access_files, num_outbound_cmds, is_host_login, is_guest_login, count, srv_count, serror_rate, srv_serror_rate, rerror_rate, srv_rerror_rate, same_srv_rate, diff_srv_rate, srv_diff_host_rate, dst_host_count, dst_host_srv_count, dst_host_same_srv_rate, dst_host_diff_srv_rate, dst_host_same_src_port_rate, dst_host_srv_diff_host_rate, dst_host_serror_rate, dst_host_srv_serror_rate, dst_host_rerror_rate, dst_host_srv_rerror_rate]` + `["attack_name", "difficulty"]`.
Categorical (3): `protocol_type, service, flag`. Numeric (38): the rest.

### 6.2 Steps (order matters; step numbers appear in leakage test)

1. Load both files. `label = 0 if attack_name == "normal" else 1`. Keep `attack_name` as metadata and map to 4 families (`DoS, Probe, R2L, U2R, normal`) via a dict in `config.py` for error analysis. Unknown names → `"other"`.
2. Carve `val_300` (stratified, seed 999) out of `KDDTrain+`. Remainder = `train_pool`.
3. From `train_pool`, draw nested stratified subsets per seed: for each seed in SEEDS, draw N=300 stratified, then take the first 150 / first 50 *after a stratified shuffle* so each prefix is itself label-balanced to the natural ratio ±1. Save index lists to `splits.json`.
4. From `KDDTest+`, draw `test_eval_500` (stratified by label, seed 1234). Assign `record_id = f"T{orig_row_index:06d}"`.
5. **Fit on `train_pool` only:**

- `LOG1P_COLS`: numeric columns with skew > 5 on `train_pool` (expect `duration, src_bytes, dst_bytes, count`-like columns). Apply `np.log1p` (clip negatives to 0 first).
- Winsorize each numeric column to the [0.5, 99.5] percentile of `train_pool` (prevents one outlier from squashing the [0, π] range).
- Mutual information: `mutual_info_classif(X_numeric_logged, y, random_state=42)` on the 38 numeric columns.
- **Selection rule:** greedy top-4 by MI **subject to |Spearman ρ| < `MI_REDUNDANCY_THRESHOLD` (=0.9)** with already-selected features. Rationale: raw top-MI features are often near-duplicates (e.g. `serror_rate` / `srv_serror_rate`), wasting scarce qubits. Set the threshold to `None` in `config.py` to get plain top-4. Log both lists in `experiment_results.json → data`.
- `MinMaxScaler(feature_range=(0, np.pi))` on the 4 selected, post-winsorize, post-log1p columns. **At transform time, `np.clip(X, 0, np.pi)`** (test values can exceed the train range; unclipped values wrap around the rotation and silently corrupt the encoding).
- Full-feature preprocessor (classical only): `ColumnTransformer([log1p+winsorize+StandardScaler on 38 numeric], [OneHotEncoder(handle_unknown="ignore") on 3 categorical])`.
6. Save: `models/preprocessor_full.joblib`, `models/scaler4.joblib` (a small sklearn `Pipeline` or custom class wrapping steps log1p→winsorize→minmax→clip, with the selected column names), `models/baseline_stats.json` (per-selected-feature mean/std of **normal** class in train_pool, in the post-log1p raw space, plus min/max), `data/processed/prepared.joblib`, `splits.json`.
7. Leakage unit test (`tests/test_schemas.py` + gate 1): fitted `MinMaxScaler.data_min_/data_max_` must equal those recomputed from `train_pool` alone; `test_eval_500` indices must not appear in any train/val index list; train/val index sets disjoint.

### 6.3 Public API

```
def prepare(force: bool = False) -> "Prepared": ...
@dataclass
class Prepared:
    selected_features: list[str]; mi_scores: dict[str, float]
    X4_train: dict[tuple[int,int], np.ndarray]   # key (seed, N) -> (N,4) in [0,pi]
    y_train:  dict[tuple[int,int], np.ndarray]
    Xfull_train: dict[tuple[int,int], "scipy.sparse|np.ndarray"]
    X4_val: np.ndarray; y_val: np.ndarray; Xfull_val: ...
    X4_test: np.ndarray; y_test: np.ndarray; Xfull_test: ...
    test_meta: pd.DataFrame    # record_id, attack_name, attack_family, raw 41 columns
def load_prepared() -> Prepared
def transform_raw(df_raw41: pd.DataFrame, models_dir="models") -> tuple[np.ndarray, "matrix"]:   # (X4, Xfull) for inference/uploads
```

CLI: `python -m src.data_pipeline --prepare [--force]`.

### 6.4 Data fetch and fallback (`scripts/fetch_data.py`)

```
MIRRORS = [  # VERIFY TONIGHT — mirror URLs rot. Manual source: https://www.unb.ca/cic/datasets/nsl.html or Kaggle "NSL-KDD".
  "https://raw.githubusercontent.com/defcom17/NSL_KDD/master/{name}",
  "https://raw.githubusercontent.com/jmnwong/NSL-KDD-Dataset/master/{name}",
]  # name in {"KDDTrain%2B.txt", "KDDTest%2B.txt"}
```

Flow: if both files already in `data/raw/` and valid (43 columns; train 125,973 ± 50 rows; test 22,544 ± 50) → exit 0. Else try each mirror with timeout 20 s. Else call `make_synthetic_nslkdd.py` (125,973 / 22,544 rows, same 43-column schema, class-conditional distributions, **10 % distribution shift in test** to mimic KDDTest+) and write `data/raw/DATA_SOURCE.txt = "synthetic"`. Real data writes `"nsl-kdd"`. `app.py` and `experiment_results.json → data.source` read that file; **synthetic ⇒ permanent red banner "SYNTHETIC DATA — not valid for research claims"**.

---

## 7. Module 2 — Models

### 7.1 Classical (`src/classical_models.py`)

Four classical model families, all with fixed `random_state`:

`model_family` | Estimator | Input

`rf_full` | `RandomForestClassifier(n_estimators=200, n_jobs=-1, random_state=seed)` | full preprocessed (38 numeric + one-hot)

`rf_4f` | same | the same 4 [0,π] features the VQC sees

`lr_full` | `LogisticRegression(max_iter=2000, random_state=seed)` | full preprocessed

`lr_4f` | same | 4 features

Trained on every (seed, N) subset in the sweep. Save the **N=300, seed 0** instances as `models/{family}.joblib` (primaries). Hyperparameters are fixed (no tuning) so the comparison cannot be accused of favoring any branch; report this.

### 7.2 Quantum (`src/quantum_models.py`)

```
VARIANTS = {
  "zz_linear": dict(feature_map=("zz", "linear"), reps=1),   # ZZFeatureMap(4, reps=1, entanglement='linear')
  "z_none":    dict(feature_map=("z",  None),     reps=1),   # ZFeatureMap(4, reps=1)  (no entanglement in the encoding)
}
ANSATZ = dict(n=4, reps=1, entanglement="reverse_linear")     # RealAmplitudes, 8 trainable params
def train_vqc(variant: str, X, y, seed: int, maxiter: int, optimizer: str = "COBYLA") -> tuple[VQC, dict]:
    """Returns (fitted clf, info) where info = {loss_history, n_fn_evals, train_time_s, sampler_mode, shots}."""
```

- Set `algorithm_globals.random_seed = seed` and `np.random.seed(seed)` before building. Initial point: `np.random.default_rng(seed).uniform(-np.pi, np.pi, 8)` for **every** variant (identical init across variants).
- `callback=lambda w, loss: history.append(float(loss))`.
- Optimizer: `COBYLA(maxiter=maxiter)` default. If `sampler_mode == "v2_shots"`, use `SPSA(maxiter=maxiter)` instead and record it (COBYLA is noise-sensitive). Same optimizer for every variant in a comparison.
- **Known confound (must appear in the UI caption for Exp A):** `z_none` removes entanglement from the *feature map only*; the `RealAmplitudes` ansatz still contains CX gates, so the full circuit is still entangling. Exp A therefore measures "does entangling *data encoding* help", not "does entanglement help". Optional extra variant if time allows (Hour 5+): `z_none` + `RealAmplitudes(entanglement=[])`-equivalent (ansatz with no CX) as `z_none_noansatzent` for a truly product-state model. Skip if behind.

---

## 8. Module 3 — Experiment runner (`src/run_experiments.py`)

### 8.1 CLI contract

```
python -m src.run_experiments --stage calibrate                      # times 3 optimizer iters on N=50, prints projected total
python -m src.run_experiments --stage classical                      # all classical runs (seconds)
python -m src.run_experiments --stage quantum --maxiter 100 --seeds 0 1 2 --jobs 3 [--resume]
python -m src.run_experiments --stage merge                          # runs/*.json → experiment_results.json
python -m src.run_experiments --stage all
```

`--jobs` uses `joblib.Parallel(n_jobs=..., backend="loky")` with `OMP_NUM_THREADS=1` set per worker. `--resume` skips run_ids whose `runs/{run_id}.json` exists. Quantum queue order (priority): `vqc_zz_linear_n300_s0` first (primary), then `vqc_z_none_n300_s0`, then N=50/150 seed 0 both variants, then seeds 1, 2.

### 8.2 Run IDs

`{family}_{variant|full|4f}_n{N}_s{seed}` e.g. `rf_full_n300_s0`, `vqc_zz_linear_n150_s1`.

### 8.3 Experiments

- **A — Entanglement ablation:** `zz_linear` vs `z_none`, N=300, same features/split/init/optimizer/maxiter, seeds 0–2.
- **B — Low-data learning curve:** `rf_full, rf_4f, lr_full, lr_4f, vqc zz_linear` (+ `z_none` at all N since it is cheap), N ∈ {50,150,300}, seeds 0–2, all evaluated on the **same** `test_eval_500`. Metrics: Macro-F1, Attack Recall, FPR (+ precision, accuracy).
- **C — Cost:** per run: `train_time_s`, `infer_ms_per_sample` (mean of 3 passes over the 500 test rows; for VQC use `VQCInfer`), circuit `depth`, `size`, `count_ops`, `n_trainable_params`, `n_fn_evals`.
- **D — Disagreement triage (the operational hook, tested not assumed):** using the primary models on `test_eval_500`:

- *Fact:* in binary classification, two disagreeing models always contain exactly one error, so "precision of catching an error" is trivially 100 %. **Do not report it as a result.**
- *Real question:* of the primary RF's errors, what fraction does the flag surface (**coverage**), at what analyst workload (**flag rate**), compared to cheap classical triage at the **same number of flagged records K**?
- Compare at K = number of RF-vs-VQC disagreements: (i) RF-vs-VQC, (ii) RF-full-vs-LR-full, (iii) RF-full-vs-RF-4f, (iv) RF-full lowest-confidence K (smallest |p−0.5|), (v) random K (expected value, report analytically).
- Report `rf_errors_caught`, `coverage = caught / rf_total_errors`, `review_yield = caught / K`. If (i) ≤ (iv), say so on the slide.
- **Seed-variance honesty:** report mean ± std across seeds; with N_test=500 a 95 % binomial CI on an accuracy near 0.8 is about ±3.5 pts. The UI shows ± bars; differences inside the bars are labeled "not distinguishable".

### 8.4 Metric definitions (`src/metrics.py`)

Positive class = attack (1). `attack_recall = TP/(TP+FN)`, `fpr = FP/(FP+TN)`, `attack_precision = TP/(TP+FP)`, `precision_macro`, `macro_f1` via sklearn `average="macro"`. Confusion matrix layout `[[TN, FP],[FN, TP]]`. Guard zero-division → 0.0 with `zero_division=0`.

### 8.5 Time budget (do not guess — measure)

`--stage calibrate` runs 3 iterations on N=50 and prints `sec_per_iter_per_sample`. Projected cost of a run ≈ `maxiter × N × sec_per_iter_per_sample`. Pick `maxiter` so that the **total quantum matrix finishes within ≤ 150 min wall-clock at `--jobs 3`**. Same `maxiter` for every VQC run (fairness). If the full matrix does not fit: drop to seeds {0} for N=300 and keep seeds {0,1,2} for N=50/150, and say so in the report. Nothing about the matrix may block the dashboard (rule 6).

---

## 9. Module 4 — Inference and disagreement engine (`src/inference.py`)

```
@dataclass
class Bundle:
    scaler4; preprocessor_full; rf_full; rf_4f; lr_full; lr_4f; vqc: VQCInfer
    baseline: dict            # from models/baseline_stats.json
    selected_features: list[str]
def load_bundle(models_dir: str = "models") -> Bundle                       # app wraps in st.cache_resource
def predict_frame(df_raw41: pd.DataFrame, bundle: Bundle, thr_vqc: float = 0.5) -> pd.DataFrame   # exact test_predictions.csv schema
def explain_record(row: pd.Series, bundle: Bundle) -> dict                    # per-feature z-score vs normal baseline + text reason
def rank_for_review(df_pred: pd.DataFrame) -> pd.DataFrame                    # adds priority_score, rank
```

CLI: `python -m src.inference --build-predictions` → writes `artifacts/test_predictions.csv` for `test_eval_500` using primary models. The dashboard's test-batch view reads that CSV (instant); only uploads and the Single-Packet Inspector's "re-run live" button call `predict_frame`.

**Disagreement definitions**

- `disagreement` = `rf_full_pred != vqc_pred` (production-style RF vs VQC).
- `disagree_rf4f_vqc` = `rf_4f_pred != vqc_pred` (same-input fairness control).
- `disagree_rf_lr` = `rf_full_pred != lr_full_pred` (classical-only control).
- `disagreement_type`: `none | rf_attack_vqc_normal | rf_normal_vqc_attack`.

**Priority score (rank descending):**
`priority = 0.6·|rf_full_proba_attack − vqc_proba_attack| + 0.4·min(1, mean_abs_z / 3)`
where `mean_abs_z` = mean of |z| over the 4 selected features vs the **normal** baseline. Non-disagreeing records get `priority` too (so "top suspicious" is rankable), but the queue filters on `disagreement == True`.

**Single-packet explanation:** per selected feature: raw value (post-log1p space and original units where invertible), z-score, direction (↑/↓), plus one deterministic sentence: *"RF (full features) says ATTACK (p=0.93); VQC (4 features) says NORMAL (p=0.41). Largest deviation: `src_bytes` +3.2σ. Ground truth: ATTACK (neptune/DoS) → RF correct."* No LLM calls in the app.

---

## 10. Artifact schemas (contract between backend and UI)

`src/schema.py` exports `TEST_PRED_COLUMNS` and `validate_results(d)` / `validate_predictions(df)`; `tests/test_schemas.py` runs both against mock and real artifacts. Missing optional blocks are allowed; missing required keys fail the gate.

### 10.1 `artifacts/experiment_results.json`

```
{
  "schema_version": "1.0",
  "generated_at": "2026-12-18T14:03:11+05:30",
  "environment": {
    "python": "3.11.x", "qiskit": "x.y.z", "qiskit_machine_learning": "x.y.z",
    "sklearn": "x.y.z", "sampler_mode": "v1_exact | v2_shots", "shots": null,
    "optimizer": "COBYLA | SPSA", "maxiter": 100, "cpu": "string", "seeds": [0,1,2]
  },
  "data": {
    "source": "nsl-kdd | synthetic",
    "train_pool_rows": 125673, "val_rows": 300, "test_eval_rows": 500,
    "selected_features": ["f1","f2","f3","f4"],
    "mi_scores": {"f1": 0.31},
    "mi_redundancy_threshold": 0.9,
    "test_class_counts": {"normal": 0, "attack": 0}
  },
  "runs": [
    {
      "run_id": "vqc_zz_linear_n300_s0",
      "model_family": "rf_full | rf_4f | lr_full | lr_4f | vqc",
      "variant": "full | 4f | zz_linear | z_none",
      "n_train": 300, "seed": 0, "is_primary": true,
      "metrics": {"macro_f1": 0.0, "precision_macro": 0.0, "attack_precision": 0.0,
                  "attack_recall": 0.0, "fpr": 0.0, "accuracy": 0.0},
      "confusion_matrix": [[0,0],[0,0]],
      "per_family_recall": {"DoS": 0.0, "Probe": 0.0, "R2L": 0.0, "U2R": 0.0},
      "recall_seen_attacks": 0.0,
      "recall_unseen_attacks": 0.0,
      "n_unseen_attacks_in_test": 0,
      "cost": {
        "train_time_s": 0.0, "infer_ms_per_sample": 0.0, "n_fn_evals": 0,
        "circuit": {"num_qubits": 4, "depth": 0, "size": 0, "count_ops": {"cx": 0},
                    "n_feature_params": 4, "n_trainable_params": 8}
      },
      "loss_history": [0.0]
    }
  ],
  "aggregates": [
    {"model_family": "vqc", "variant": "zz_linear", "n_train": 300, "n_seeds": 3,
     "macro_f1_mean": 0.0, "macro_f1_std": 0.0,
     "attack_recall_mean": 0.0, "attack_recall_std": 0.0,
     "fpr_mean": 0.0, "fpr_std": 0.0, "train_time_s_mean": 0.0}
  ],
  "primary_run_ids": {"rf_full": "rf_full_full_n300_s0", "rf_4f": "rf_4f_4f_n300_s0",
                      "lr_full": "lr_full_full_n300_s0", "vqc": "vqc_zz_linear_n300_s0"},
  "disagreement_analysis": {
    "n_test": 500, "rf_total_errors": 0, "k_flagged": 0, "flag_rate": 0.0,
    "among_disagreements": {"rf_right_vqc_wrong": 0, "vqc_right_rf_wrong": 0},
    "triage_comparison": [
      {"method": "rf_vs_vqc", "flagged": 0, "rf_errors_caught": 0, "coverage": 0.0, "review_yield": 0.0},
      {"method": "rf_vs_lr", "flagged": 0, "rf_errors_caught": 0, "coverage": 0.0, "review_yield": 0.0},
      {"method": "rf_vs_rf4f", "flagged": 0, "rf_errors_caught": 0, "coverage": 0.0, "review_yield": 0.0},
      {"method": "rf_low_confidence_k", "flagged": 0, "rf_errors_caught": 0, "coverage": 0.0, "review_yield": 0.0},
      {"method": "random_k_expected", "flagged": 0, "rf_errors_caught": 0.0, "coverage": 0.0, "review_yield": 0.0}
    ]
  },
  "notes": ["free-text caveats shown in the UI, e.g. 'seeds 1-2 skipped for N=300 (time budget)'"]
}
```

Required top-level keys: `schema_version, environment, data, runs, aggregates, primary_run_ids`. `disagreement_analysis` and `notes` optional (UI shows "pending" if absent). `is_primary` true only for the four `primary_run_ids`.

### 10.2 `artifacts/test_predictions.csv` (one row per test record, 500 rows, UTF-8, header row, bools as `True/False`)

Column | Type | Meaning

`record_id` | str | `T000123` (orig row index in KDDTest+)

`y_true` | int {0,1} | ground truth

`attack_name` | str | original label (`normal`, `neptune`, …)

`attack_family` | str | `normal/DoS/Probe/R2L/U2R/other`

`attack_seen_in_train` | bool | `True` if `attack_name` occurs anywhere in `KDDTrain+` (or is `normal`); `False` = novel attack type never present in training data (KDDTest+ contains several). Computed in `data_pipeline` from the full train file's label set.

`feat_1..feat_4` | float | selected raw (post-log1p, pre-scale) values; header names are literally `feat_1`…`feat_4`

`feat_1_name..feat_4_name` | — | **not columns**; names come from `experiment_results.json → data.selected_features`

`feat_1_z..feat_4_z` | float | z-score vs normal baseline

`mean_abs_z` | float | mean of |z|

`rf_full_pred`, `rf_4f_pred`, `lr_full_pred`, `lr_4f_pred`, `vqc_pred` | int {0,1} | hard predictions

`rf_full_proba`, `rf_4f_proba`, `lr_full_proba`, `lr_4f_proba`, `vqc_proba` | float [0,1] | P(attack)

`disagreement` | bool | `rf_full_pred != vqc_pred`

`disagreement_type` | str | `none/rf_attack_vqc_normal/rf_normal_vqc_attack`

`disagree_rf4f_vqc`, `disagree_rf_lr` | bool | controls (§9)

`rf_full_correct`, `vqc_correct` | bool | vs `y_true`

`priority` | float [0,1] | §9 formula

`rank` | int | 1 = review first (over all rows)

Exact column order = `schema.TEST_PRED_COLUMNS`. For uploaded CSVs (no `y_true`) the ground-truth columns are filled with `NaN`/empty and the UI hides the ground-truth check.

### 10.3 Uploaded-CSV contract

Header optional; if absent, the 41 (or 43) NSL-KDD column order is assumed. Required: the 41 feature columns. Rows > 500 are truncated with a visible warning. Unknown `service`/`flag` values are handled by `OneHotEncoder(handle_unknown="ignore")`.

---

## 11. Module 5 — Dashboard (`app.py`) — 3 tabs

Global: `st.set_page_config(layout="wide", page_title="Q-Sentinel")`; `.streamlit/config.toml`: `[theme] base="dark" primaryColor="#00E5A8" backgroundColor="#0B0F14" secondaryBackgroundColor="#131A22" textColor="#E6EDF3"`. Plotly template `plotly_dark`. Load artifacts via `@st.cache_data`; models via `@st.cache_resource`. If `st.plotly_chart(..., use_container_width=True)` warns on your Streamlit version, switch to the replacement the warning names. Persistent footer/banner on every tab: *"Noiseless simulator · 4 features · N≤300 · single 500-row test sample. Results indicate complementary behavior, not quantum advantage."* Red banner if `data.source == "synthetic"`.

**Tab 1 — Threat Detection & Disagreement Triage**

1. KPI cards: Total Scanned, Flagged Attacks (`vqc_pred==1 or rf_full_pred==1`), Model Disagreements, **RF errors surfaced by disagreement** (coverage from `disagreement_analysis`).
2. Source selector: "Test batch (500)" | "Upload CSV" (cap 500). Sidebar filters: disagreement only, disagreement type, attack family, min priority.
3. Investigation Queue table sorted by `rank`; disagreement rows highlighted (pandas Styler or column config). Row selection → inspector.
4. **Single-Packet Deep Inspector:** feature bar chart of z-scores, per-model probability bars (RF-full, RF-4f, LR, VQC), the §9 explanation sentence, ground-truth check badge (hidden when no `y_true`), and a "re-run VQC live" button (<2 s, uses `VQCInfer`).

**Tab 2 — Classical vs Quantum Benchmarks**

1. Table from `primary_run_ids`: Macro-F1, Precision(macro), Attack Recall, FPR for RF(full), RF(4f), LR(full), VQC.
2. Plotly grouped bars of the four metrics.
3. 2×2 confusion matrix heatmaps (`px.imshow`, annotated) for the four models.
4. Caption: "RF(4f) is the apples-to-apples comparator for VQC; RF(full) shows what the extra features buy."

**Tab 3 — Quantum Behaviour Lab**

1. Circuit diagram: `st.image(artifacts/circuit_zz_linear.png)` (pre-rendered offline with `fm.compose(ansatz).decompose().draw("mpl")`; fall back to `st.code(circuit_zz_linear.txt)`).
2. Exp A chart: grouped bars `zz_linear` vs `z_none` with ±std error bars; caption with the §7.2 confound.
3. Exp B chart: learning curve (x = N, y = Macro-F1; also Attack Recall tab), one line per model family on the 4-feature input plus `rf_full` dashed, error bands over seeds.
4. Exp C table: train time, inference ms/sample, depth, gate count, params, function evals, for every model family at N=300.
5. Exp D panel: workload-matched triage bar chart (`coverage` per method at equal K) with the headline sentence generated from the numbers, not hard-coded.
6. Loss-curve plot (`loss_history`) for the primary VQC.

---

## 12. `requirements.txt` policy

Generated by `pip freeze` after the smoke test passes (§4). Commit it. `pylatexenc` and `matplotlib` are required for `circuit.draw("mpl")`.

---

## 13A. LIVE-EVENT SCHEDULE (v2, supersedes §13 where they conflict)

Pre-flight is folded into Hour 1. **Order inside H1 (single developer, VS Code):** (1) environment + smoke test, (2) data fetch, (3) scaffold + data pipeline + classical models, (4) commits #1 and #2 and first push (§17). Do (1) and (2) while any code is being written or generated, since pip installs and downloads run unattended.

Block | Work | Gate (must pass before moving on)

**H1** (min 0–60) | A: venv, install, `smoke_test_qiskit.py`, `fetch_data.py` (§4, §6.4). B: `config.py`, `schema.py`, `metrics.py`, `data_pipeline.py` (incl. `attack_seen_in_train`), `classical_models.py`. Run `--prepare`, `--stage classical`. | Smoke test green (versions printed, `sec_per_iter_per_sample` measured); leakage tests pass; classical runs exist; 4 features printed. **If smoke test still fails at minute 45: switch Qiskit pin per §4 resolution rule; at minute 75: tell me and we reassess (fallback PS 2.3).**

**H2** (60–120) | `qiskit_compat.py`, `quantum_models.py`, `run_experiments.py`. `--stage calibrate`. **Launch the P0 quantum queue by minute 120:** `vqc_zz_linear_n300_s0`, then `vqc_zz_linear_n50_s0`, `n150_s0`. | One run JSON written; `VQCInfer` ≥ 95 % agreement with `clf.predict`; background process running.

**H3** (120–180) | `inference.py`, `--build-predictions`, `pick_scenarios.py`. `app.py` skeleton + Tab 1 against mock artifacts, switch to real as soon as the primary run lands. | `validate_predictions` passes; single record < 2 s; disagreement count > 0; Tab 1 cold-starts on real data.

**H4** (180–240) | Tab 1 polish (scenario shortcuts, "How it works" strip, Inspector). Tab 2 incl. seen-vs-unseen recall chart. Queue P1 runs: `z_none_n300_s0`, `z_none` N=50/150, then seeds 1–2 for N=50/150. | Tab 2 numbers match JSON (3 spot checks); scenarios display correctly.

**H5** (240–300) | Tab 3 (circuit image, Exp A/B charts with whatever runs exist, "pending" otherwise). Exp D panel (P1 minimum set). `--stage merge`. | Every Tab 3 panel renders real or "pending"; no exceptions anywhere.

**H6** (300–360) | Freeze artifacts. Cold-start test. Rehearse demo twice. Draft slides (§16.2). | Gate 6 from §13. Backup screen recording exists.

**H7–8** | Slides final, rehearsal, buffer. | Deck + demo run clean in under 3 minutes.

**Behind-schedule triggers:** if H2's launch slips past minute 150, run seed 0 only everywhere and apply the §14 cut list immediately. Never trade away the P0 demo path for P1 charts.

---

## 13. (Reference) Original 6-Hour Solo Execution Checklist — subordinate to §13A

**Hour 0 — Pre-flight (tonight, off the clock).** Venv, install, `smoke_test_qiskit.py` green, data downloaded (or synthetic fallback verified), `requirements.txt` frozen, this file in the repo root.
*Gate 0:* `python scripts/verify_gate.py --hour 0` → prints Qiskit/QML versions, sampler mode, `sec_per_iter_per_sample`, data source.

**Hour 1 — Data + classical.**
Build `config.py`, `schema.py`, `metrics.py`, `data_pipeline.py`, `classical_models.py`. Run `--prepare`. Run `--stage classical`. Write `make_mock_artifacts.py` (UI unblocker) and `tests/test_schemas.py`.
*Gate 1:* leakage tests pass (§6.2 step 7); `test_eval_500.csv` and `val_300.csv` exist; `rf_full` Macro-F1 on test sanity > 0.60 (real NSL-KDD test is hard because of distribution shift, so do not expect > 0.9; if you see > 0.97 suspect leakage); every classical run JSON present; 4 selected features printed.

**Hour 2 — Quantum core, then LAUNCH.**
Build `qiskit_compat.py` (already smoke-tested), `quantum_models.py` (train + `VQCInfer`), `run_experiments.py`. Run `--stage calibrate`; choose `maxiter`. Verify `VQCInfer` ≥ 95 % agreement with `clf.predict` on 50 val samples. Render and save the two circuit PNGs.
*Gate 2:* one N=50 VQC run completes and writes `runs/*.json` with `loss_history` decreasing on average; **by minute 120 the background matrix is running** (`--stage quantum --resume --jobs 3 &`). If the gate fails at minute 100, cut to seed 0 only and launch anyway.

**Hour 3 — Inference + Tab 1 (while the matrix runs).**
`inference.py` (`load_bundle`, `predict_frame`, `explain_record`, `rank_for_review`). Build `app.py` skeleton and Tab 1 against mock artifacts. As soon as `vqc_zz_linear_n300_s0` lands, run `--build-predictions` and switch the UI to real data.
*Gate 3:* `validate_predictions` passes on the real CSV; single-record inference < 2 s measured; Tab 1 renders on mock **and** real artifacts with no exception; disagreement count > 0 (if 0, check class mapping / threshold before continuing).

**Hour 4 — Tab 1 polish + Tab 2.**
Upload path (500-row cap, progress bar), Inspector, Tab 2 tables/charts/confusion matrices. `--stage merge` periodically to refresh `experiment_results.json`.
*Gate 4:* Tab 2 numbers equal `experiment_results.json` primaries exactly (spot-check 3 values by hand).

**Hour 5 — Tab 3 + Experiment D.**
Circuit image, Exp A/B/C charts with error bars, `disagreement_analysis` computation (`--stage merge` computes it) and panel, loss curves.
*Gate 5:* every Tab 3 panel renders with real or "pending" state; `disagreement_analysis.triage_comparison` has all five methods; K equal across methods.

**Hour 6 — Freeze and harden.**
Wait for or kill the matrix, final `--stage merge`, final `--build-predictions`, freeze `artifacts/` (copy to `artifacts_frozen_YYYYMMDD/`). Cold-start test: fresh terminal, `streamlit run app.py`, click everything. Write the one-paragraph honest conclusion from the real numbers into `notes`. Prepare a backup screen recording or screenshots in case of demo failure.
*Gate 6:* `python scripts/verify_gate.py --hour 6` passes schema validation on real artifacts; app cold-starts in < 15 s; no `.fit(` call reachable from `app.py` (`grep -n "\.fit(" app.py src/inference.py` is empty).

**Hours 7–8 (outside the 6 coding hours):** 3 scripted scenarios (a case where RF is right and VQC wrong, one where VQC is right and RF wrong, one both-agree-correct), slide deck, 3-minute demo rehearsal ×2.

---

## 14. Cut list (apply in this order if behind)

1. Seeds 1–2 at N=300 → keep seed 0 only.
2. `z_none_noansatzent` variant.
3. `lr_4f` and loss-curve panel.
4. Upload CSV (keep test-batch only).
5. `rf_vs_rf4f` triage control (keep `rf_low_confidence_k`; it is the most important control).
**Never cut:** leakage tests, the RF(4f) comparator, the workload-matched triage comparison, the caveat banner.

## 15. Known risks

Risk | Mitigation

`qiskit-machine-learning` / `qiskit` version mismatch | Hour-0 smoke test; all version logic isolated in `qiskit_compat.py`

Shot noise stalls COBYLA (V2 sampler) | Auto-switch to SPSA, recorded in `environment.optimizer`

Dataset download fails | Mirrors → manual → synthetic with red banner

VQC trains slowly | `calibrate` stage sizes `maxiter`; resumable per-run JSON; primary run queued first

N=500 test noise hides differences | Report ±std over seeds and ±binomial CI; label overlaps "not distinguishable"

Distribution shift in KDDTest+ lowers all scores | Expected; show `per_family_recall`, do not hide it

Class mapping flipped in VQC probabilities | Gate 2 agreement check between `VQCInfer` and `clf.predict`

Demo scenarios look cherry-picked | Label them "illustrative"; always show the aggregate rates next to them (§16.1)

Unseen-attack recall is near zero for every model | Report it as-is; it is a known property of KDDTest+ and a useful honest finding, not a bug

---

## 16. Demo, scenarios and presentation (v2)

### 16.1 Scenario picker (`scripts/pick_scenarios.py`)

Deterministic, reads `artifacts/test_predictions.csv`, writes `artifacts/scenarios.json` and `data/samples/sample_traffic.csv` (20 raw 41-column rows, mixed normal/attack, for the upload demo).

Selection rules (highest `priority` within each class; ties broken by `record_id`):

- **S1 "Quantum caught what RF missed":** `vqc_correct == True and rf_full_correct == False`.
- **S2 "RF right, VQC wrong":** `rf_full_correct == True and vqc_correct == False`. Shown on purpose: it is the honest counter-example.
- **S3 "Novel attack":** `attack_seen_in_train == False`. Prefer one where both models are correct; if none, show one where both miss and say so.
- If a class is empty, omit it and print the reason. Do **not** relax the rules to manufacture a good story.

```
[{"id": "S1", "title": "string", "record_id": "T000123", "why": "one sentence from the data", "illustrative": true}]
```

UI: sidebar "Demo scenarios" buttons jump the Inspector to each `record_id`, with the fixed caption *"Illustrative examples. Overall rates: [rf error coverage, vqc recall, …]"* pulled live from `experiment_results.json`.

### 16.2 Slide outline (7 slides, 3-minute talk + 2 min demo)

1. **Problem:** analysts drown in alerts; one model can be confidently wrong.
2. **Idea:** two very different models; where they disagree, a human looks first.
3. **How it works:** pipeline (data → 4 features → RF/LR + VQC), the circuit diagram, the Investigation Queue screenshot.
4. **Live demo** (≤ 2 min, script below).
5. **Results:** one headline sentence generated from the numbers (macro-F1 table, seen-vs-unseen recall, triage coverage at equal workload).
6. **What we learned and what this does not show:** noiseless simulator, 4 features, small N, dated dataset.
7. **Next:** noisy simulation / hardware, richer encodings, modern datasets, kernel methods.

### 16.3 Demo script (rehearse until it is boring)

1. (15 s) Open Tab 1, point at KPI cards and the red banner-free "real data" label.
2. (30 s) S1 scenario → Inspector: feature z-scores, four model bars, one-sentence explanation, ground truth reveal.
3. (20 s) S2 scenario: "and here is where the quantum model is wrong; this is why we never trust one model."
4. (20 s) S3 novel attack: show seen-vs-unseen recall.
5. (25 s) Tab 2: one table + one chart. Say the headline number.
6. (10 s) Tab 3: circuit image and the Exp A bars. Stop talking.
7. Backup: if anything breaks, play the screen recording.

### 16.4 Expert Q&A (2-sentence answers, memorize)

- *Why quantum if 4 qubits is classically simulable?* We never claim advantage. This is a measured feasibility study of when a variational circuit behaves usefully and what it costs.
- *Why not a quantum kernel?* VQC is what the problem statement names and gives us a trainable circuit to ablate; kernel methods are listed as future work.
- *Noise?* Noiseless simulator, so hardware would likely do worse; we state that on every results page.
- *Why NSL-KDD?* Standard comparable benchmark with unseen attack types in the test set; the pipeline is dataset-agnostic.
- *Is N = 500 enough?* It is a limit; that is why we report seeds and error bars and label overlaps "not distinguishable".

---

## 17. GitHub publishing (instructions for the coding agent)

Goal: the complete source code, frozen demo artifacts and a clear README live in the user's own GitHub repository, pushed incrementally so nothing is lost and judges can inspect the history.

### 17.1 Authentication rules (read before running any git command)

- The user is on **Windows (PowerShell)** and the GitHub CLI (`gh`) is **not installed**. **Do not install it and do not depend on it.** Use plain `git` only (Git for Windows ships Git Credential Manager). Check with `git --version`, `git config user.name` and `git config user.email`.
- Use the credentials already configured on this machine. After adding the remote, test access with `git ls-remote origin` (it must succeed; on a brand-new empty repo it prints nothing).
- **Never** ask the user to paste a token or password into chat. **Never** write a token into any file, remote URL, environment dump, commit, or log.
- If not authenticated: stop, tell the user to run `git push -u origin main` **themselves** in their own terminal once (this triggers the Git Credential Manager sign-in; they should pick the "device code" option if offered and complete it in their chosen browser), and wait. Do not try workarounds.
- If `user.name` / `user.email` are unset, ask the user once and set them with `git config --global`.
- **The repository already exists** (created by the user): `https://github.com/AdarshTupsakri/Quantum-Machine-Learning-for-Cybersecurity` (remote URL: `https://github.com/AdarshTupsakri/Quantum-Machine-Learning-for-Cybersecurity.git`). Do **not** create, delete, rename or change settings of any repository. Only add the remote and push to this one.

### 17.1b Browser isolation rule (added after a previous agent run damaged the user's browser)

- **Do all GitHub work from the terminal** with `git` and `gh`. Do **not** open, drive, automate or screenshot any browser to create repos, push code, edit files or change settings on github.com. No browser tool, no computer-use, no Playwright/Selenium against the user's GitHub session.
- **Never touch the user's browser state:** no reading cookies or saved passwords, no editing browser profiles, flags or settings, no installing or enabling extensions, no killing or restarting browser processes.
- **Do not use the browser that was affected previously.** Ask the user once, in one line: *"Which browser should I avoid, and which one should open for the GitHub login?"* Then use only a **different** browser, or a private/incognito window of a different one.
- **If a browser sign-in is unavoidable** (e.g. the Git Credential Manager prompt on the first push): the agent only runs the command and prints the code and URL; **the user completes the login by hand** in the chosen browser. The agent then continues only after `gh auth status` succeeds. To point `gh` at a specific browser, set it via `gh config set browser "<command or full path of the other browser>"` or the `GH_BROWSER` environment variable (if the installed `gh` version supports it); otherwise ask the user to open the printed URL manually in the other browser.
- If anything about a browser looks wrong afterwards (windows closing, profiles resetting), **stop and report it**; do not try to repair the browser.

### 17.2 Setup (Hour 1, right after the scaffold exists)

```
git init -b main
# create .gitignore (17.3) and README.md stub (17.4) first
git add .gitignore README.md ARCHITECTURE.md requirements.txt src scripts tests app.py .streamlit
git status                       # verify NO .venv, data/raw or large files are staged
git commit -m "Initial project setup and scaffolding"      # COMMIT #1 (must not include TEAM.md)
git remote add origin https://github.com/AdarshTupsakri/Quantum-Machine-Learning-for-Cybersecurity.git
git ls-remote origin             # MUST print nothing (repo is empty). If it prints refs, STOP and tell the user (see rule 1 below).
git branch -M main
git push -u origin main          # first push may open the Git Credential Manager sign-in: the USER completes it by hand (§17.1b)
```

**Organizer repository rules (mandatory):**

1. **Fresh public repository, created after kickoff, and EMPTY.** The user created it on github.com. It must have **no** auto-generated README, `.gitignore` or license, because GitHub would record that as commit #1 and break the organizers' "commit #1 = project scaffolding" rule. If `git ls-remote origin` shows any content, stop and tell the user to recreate the repo empty (or ask the organizers); do not work around it with force-push. **Never fork** an existing repository and never import, copy or upload previously developed code (including code from the user's earlier projects). Visibility must be **public** and must stay public.
2. **Commit #1** = initial project setup and scaffolding (the command above).
3. **Commit #2 (mandatory)** = a `TEAM.md` file with the exact team name and PS ID, committed and pushed immediately after commit #1, before any other work:

```
cat > TEAM.md << 'EOF'
# Team Details

Team Name: A Square
PS_ID: 2.2
EOF
git add TEAM.md
git commit -m "Add team name and PS ID"                   # COMMIT #2
git push origin main
```

   Keep the wording exactly `Team Name: A Square` and `PS_ID: 2.2`. Do not rename or restyle these two lines later.
4. **Keep the development journey visible:** never squash, amend pushed commits, rebase published history or force-push. Commit often (at least every gate, §17.5), because organizers read the history.

### 17.3 `.gitignore` (create exactly this)

```
.venv/
__pycache__/
*.pyc
.ipynb_checkpoints/
.env
.DS_Store
.streamlit/secrets.toml
data/raw/
data/processed/
artifacts/runs/
artifacts_frozen_*/
.vscode/
*.log
```

**Committed on purpose (small, make the demo reproducible without retraining):** `artifacts/experiment_results.json`, `artifacts/test_predictions.csv`, `artifacts/scenarios.json`, `artifacts/*.png`, `artifacts/*.txt`, `models/` primary files (`*.joblib`, `vqc_*/weights.npy`, `vqc_*/config.json`, `baseline_stats.json`), `data/samples/sample_traffic.csv`.
**Not committed:** raw datasets (README links the source and `scripts/fetch_data.py` fetches it), processed arrays, per-run scratch JSON, virtualenv, secrets.

### 17.4 Size and safety guards

- Before every commit run: `find . -type f -size +20M -not -path "./.git/*" -not -path "./.venv/*"`. The output must be empty (GitHub rejects files > 100 MB). If a model file is large, drop it from git and note how to regenerate it in the README.
- Never `git add -A` or `git add .` without reading `git status` first.
- Never force-push, never rewrite history, never delete the remote. If a push is rejected, `git pull --rebase origin main`, resolve, push normally; if unsure, stop and tell the user.
- No secrets in the repo. If any key or token appears in a file, remove it **before** committing and tell the user.

### 17.5 Commit and push checkpoints (one per gate)

When | Commit message | Push

Immediately after repo creation | Commit #1 `Initial project setup and scaffolding` | yes

Immediately after commit #1 | Commit #2 `Add team name and PS ID` (`TEAM.md`) | yes

Hour 1 gate passes | `h1: data pipeline, classical models, leakage tests` | yes

Hour 2 gate passes | `h2: VQC training, VQCInfer, experiment runner` | yes

Hour 3 gate passes | `h3: inference engine, test_predictions, Tab 1` | yes

Hour 4 gate passes | `h4: Tab 2 benchmarks, scenarios` | yes

Hour 5 gate passes | `h5: Quantum Behaviour Lab, experiment D` | yes

Hour 6 freeze | `h6: frozen artifacts, README with results` then tag `v1.0-demo` (`git tag v1.0-demo && git push origin v1.0-demo`) | yes

Small fix-up commits between gates are fine. Commit messages stay factual (what changed), no hype. | 

### 17.6 `README.md` contents (stub in Hour 1, completed in Hour 6)

1. Title, one-sentence description, **"Team A Square · PS_ID 2.2"**, and the hackathon name (SYNTA[X], Woxsen University).
2. Screenshot(s) of Tab 1 and Tab 2 (`docs/` folder, small PNGs).
3. **How it works** in five lines (data → 4 features → RF/LR + VQC → disagreement queue → dashboard).
4. **Quickstart:**

```
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python scripts/fetch_data.py
python -m src.data_pipeline --prepare
python -m src.run_experiments --stage all --maxiter <N>
python -m src.inference --build-predictions
streamlit run app.py
```

1. **Results** table pasted from `experiment_results.json` at freeze time (primary models + unseen-attack recall), with the §11 caveat sentence.
2. **Limitations** (noiseless simulator, 4 features, small N, dated benchmark) and **Future work**.
3. Data note: NSL-KDD is not redistributed; link to the source. If `DATA_SOURCE.txt` says synthetic, say so prominently.
4. Author name and the hackathon name/date.

### 17.7 Final verification (Gate 6 addition)

After commit #2 and again after the last push, the agent runs `git log --reverse --oneline` (on PowerShell append `| Select-Object -First 3`) and asks the user to confirm on the GitHub repo page that it is **Public** and shows no "forked from" label, and (first line = scaffolding, second line = TEAM.md), and shows the user: `git status` (clean), `git log --oneline -n 8`, `git ls-remote origin main` (hash matches local `HEAD`), and prints `https://github.com/AdarshTupsakri/Quantum-Machine-Learning-for-Cybersecurity`. The user opens that URL once and confirms the README renders and the file list looks right. A fresh-clone test is optional but recommended: clone to a temp folder, run the Quickstart up to `streamlit run app.py` using the committed artifacts.

### 17.8 Windows / PowerShell notes (the bash snippets in this file are illustrative)

- Create `TEAM.md` with the agent's **file-write tool**, not a bash heredoc. Exact content: `# Team Details`, blank line, `Team Name: A Square`, `PS_ID: 2.2`.
- Venv activation: `.venv\Scripts\Activate.ps1` (if blocked, the user runs `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once).
- Large-file check (replaces `find`): `Get-ChildItem -Recurse -File | Where-Object { $_.Length -gt 20MB -and $_.FullName -notmatch '\\\.git\\|\\\.venv\\' } | Select-Object FullName, Length` — output must be empty.
- Line-ending warnings (`LF will be replaced by CRLF`) are harmless; do not "fix" them by changing git settings.
- Use `python` or `py -3` as installed; run modules as `python -m src.<module>` from the repo root.
- If `git` is not recognised, tell the user to install Git for Windows; do not install it silently.

---

## 18. VS Code workflow (v2.5)

### 18.1 One-time setup (≈ 5 min)

1. Open the repo folder in VS Code (`File → Open Folder`). Install the **Python** and **Pylance** extensions if missing.
2. Terminal → PowerShell. Create and activate the environment: `python -m venv .venv` then `.\.venv\Scripts\Activate.ps1` (if blocked: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once).
3. `Ctrl+Shift+P` → **Python: Select Interpreter** → pick `.venv`. All commands in this file run from the repo root in this activated terminal.
4. Run the pre-flight from §4 (`pip install ...`, `python scripts/smoke_test_qiskit.py`, `python scripts/fetch_data.py`). Freeze `requirements.txt` only after the smoke test passes.
5. Plug the laptop into power and set sleep to "Never" for the session (Settings → System → Power). A sleeping laptop silently kills the background quantum run.

### 18.2 Working with any AI assistant inside VS Code

- Give it this file (attach it or reference it by name) and the §0 rules. Ask for **one hour-block at a time** ("Do §13A H1 only, then stop").
- After pasting or accepting generated code, run `python -m compileall src scripts` and the matching gate before moving on. Unverified generated code is the main way to lose an hour.
- **No assistant, extension or tool may drive a browser, install global tools, or change git remotes or repository settings** (§17.1b). Git operations stay in the terminal.
- `scripts/verify_gate.py` is part of the H1 scaffold. It implements the gate checks listed in §13A (files exist, leakage asserts, schema validation, timing) and exits non-zero on failure.

### 18.3 Git from VS Code

- Prefer the terminal commands in §17.2. If using the Source Control panel, the commit messages and order in §17.5 still apply (commit #1 scaffold, commit #2 `TEAM.md`).
- The first push opens a Git Credential Manager sign-in: **the user completes it by hand** in a browser of their choice (choose "device code" if offered). Never let a tool automate this.
- Do not click VS Code's "Publish to GitHub" or "Sync Changes" for the first push; use `git push -u origin main` so the remote is exactly the pre-created repo.

### 18.4 Running long jobs on Windows

- Open a **second terminal tab** for the quantum matrix and log to a file: `python -m src.run_experiments --stage quantum --maxiter <N> --resume --jobs 3 *> artifacts\quantum_run.log`. Keep the tab open; check progress with `Get-Content artifacts\quantum_run.log -Tail 20`.
- `joblib` with process workers on Windows re-imports the main module: every runnable script **must** keep its entry point under `if __name__ == "__main__":`, and `run_experiments.py` must not execute training at import time.
- Set `OMP_NUM_THREADS=1` inside the worker function (`os.environ`), not only in the shell.
- `streamlit run app.py` runs in a third tab (default `http://localhost:8501`). Stop it with `Ctrl+C` before heavy training if the laptop gets hot or slow.

### 18.5 Clock re-base

The original schedule assumed a pre-flight night and an agent writing code in parallel; neither happened. Re-base the clock: **treat the moment `smoke_test_qiskit.py` passes as T = 0 of Hour 1's second half.** If fewer than ~5 hours remain at that point, run **P0 only** until the Hour 3 gate (seed 0 everywhere, no `z_none`, no learning curve, no Exp D) and add P1 items only if time remains. Re-check the cut list in §14 at every gate.