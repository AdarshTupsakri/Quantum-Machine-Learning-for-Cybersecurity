from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np
from qiskit.quantum_info import Statevector

from .qiskit_compat import (
    algorithm_globals, build_feature_map, build_ansatz, build_sampler,
    build_vqc, COBYLA, SPSA, circuit_cost,
)

VARIANTS = {
    "zz_linear": {"feature_map": ("zz", "linear"), "reps": 1},
    "z_none": {"feature_map": ("z", None), "reps": 1},
}
ANSATZ = {"n": 4, "reps": 1, "entanglement": "reverse_linear"}

def train_vqc(variant: str, X, y, seed: int, maxiter: int, optimizer: str = "COBYLA"):
    algorithm_globals.random_seed = seed
    np.random.seed(seed)
    cfg = VARIANTS[variant]
    kind, entanglement = cfg["feature_map"]
    fm = build_feature_map(kind, 4, cfg["reps"], entanglement or "linear")
    ansatz = build_ansatz(4, 1, "reverse_linear")
    sampler, sampler_mode = build_sampler(seed=seed)
    shots = 4096 if sampler_mode == "v2_shots" else None
    if sampler_mode == "v2_shots":
        optimizer_name = "SPSA"
        opt = SPSA(maxiter=maxiter)
    else:
        optimizer_name = optimizer
        opt = COBYLA(maxiter=maxiter)
    initial = np.random.default_rng(seed).uniform(-np.pi, np.pi, 8)
    history = []
    def record_loss(*args):
        loss = float(args[1] if len(args) == 2 else args[2])
        history.append(loss)
    clf = build_vqc(fm, ansatz, opt, sampler, initial_point=initial,
                    callback=record_loss)
    start = time.perf_counter()
    clf.fit(X, y)
    train_time = time.perf_counter() - start
    info = {
        "loss_history": history,
        "n_fn_evals": len(history),
        "train_time_s": train_time,
        "sampler_mode": sampler_mode,
        "shots": shots,
        "optimizer": optimizer_name,
    }
    return clf, info

class VQCInfer:
    def __init__(self, models_dir: str):
        from .qiskit_compat import build_feature_map, build_ansatz
        models_dir = Path(models_dir)
        config = json.loads((models_dir / "config.json").read_text(encoding="utf-8"))
        self.variant = config["feature_map"]
        entanglement = config.get("entanglement")
        self.fm = build_feature_map(self.variant, 4, config["reps"],
                                    entanglement or "linear")
        self.ansatz = build_ansatz(4, config["ansatz_reps"], "reverse_linear")
        self.circ = self.fm.compose(self.ansatz).decompose(reps=3)
        self.fparams = list(self.fm.parameters)
        self.wparams = list(self.ansatz.parameters)
        self.weights = np.load(models_dir / "weights.npy")
        self.config = config

    def predict_proba_attack(self, X: np.ndarray) -> np.ndarray:
        out = np.empty(len(X))
        for i, x in enumerate(X):
            bind = dict(zip(self.fparams, x)) | dict(zip(self.wparams, self.weights))
            probabilities = Statevector(self.circ.assign_parameters(bind)).probabilities()
            out[i] = probabilities[1::2].sum()
        return out

    def predict(self, X, thr=0.5):
        return (self.predict_proba_attack(X) >= thr).astype(int)
