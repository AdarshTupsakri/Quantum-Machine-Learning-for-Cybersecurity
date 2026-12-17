from __future__ import annotations

import warnings
import numpy as np
import qiskit
from qiskit import QuantumCircuit, transpile
from qiskit.quantum_info import Statevector

def build_feature_map(kind: str, n: int = 4, reps: int = 1, entanglement: str = "linear") -> QuantumCircuit:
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
    try:
        from qiskit.circuit.library import real_amplitudes
        return real_amplitudes(num_qubits=n, reps=reps, entanglement=entanglement)
    except ImportError:
        from qiskit.circuit.library import RealAmplitudes
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            return RealAmplitudes(num_qubits=n, reps=reps, entanglement=entanglement)

def build_sampler(seed: int = 0, shots: int = 4096):
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            from qiskit.primitives import Sampler
            return Sampler(), "v1_exact"
    except ImportError:
        from qiskit.primitives import StatevectorSampler
        return StatevectorSampler(default_shots=shots, seed=seed), "v2_shots"

from qiskit_machine_learning.algorithms.classifiers import VQC
from qiskit_machine_learning.optimizers import COBYLA, SPSA
from qiskit_machine_learning.utils import algorithm_globals

def build_vqc(feature_map, ansatz, optimizer, sampler, initial_point=None, callback=None):
    return VQC(sampler=sampler, feature_map=feature_map, ansatz=ansatz,
               optimizer=optimizer, initial_point=initial_point, callback=callback)

BASIS = ["h", "p", "rz", "ry", "cx"]
def circuit_cost(fm: QuantumCircuit, ansatz: QuantumCircuit) -> dict:
    full = fm.compose(ansatz)
    t = transpile(full, basis_gates=BASIS, optimization_level=0)
    return {"num_qubits": full.num_qubits, "depth": t.depth(), "size": t.size(),
            "count_ops": {k: int(v) for k, v in t.count_ops().items()},
            "n_feature_params": len(fm.parameters), "n_trainable_params": len(ansatz.parameters)}
