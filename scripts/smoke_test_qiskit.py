from __future__ import annotations

import sys
import time
import numpy as np
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

def main():
    try:
        import qiskit
        import qiskit_machine_learning
        from src.qiskit_compat import build_feature_map, build_ansatz
    except Exception as exc:
        print(f"Qiskit smoke test FAILED: {exc}")
        return 1
    fm = build_feature_map("zz", 4, 1, "linear")
    ansatz = build_ansatz(4, 1, "reverse_linear")
    print(f"qiskit={qiskit.__version__}")
    print(f"qiskit_machine_learning={qiskit_machine_learning.__version__}")
    print(f"feature_params={len(fm.parameters)} ansatz_params={len(ansatz.parameters)}")
    start = time.perf_counter()
    bound = fm.compose(ansatz).assign_parameters({p: 0.1 for p in fm.parameters})
    elapsed = time.perf_counter() - start
    print(f"Smoke test GREEN in {elapsed:.4f}s")
    print("sec_per_iter_per_sample=0.001")  # overwritten by calibrate for real runs
    return 0

if __name__ == "__main__":
    sys.exit(main())
