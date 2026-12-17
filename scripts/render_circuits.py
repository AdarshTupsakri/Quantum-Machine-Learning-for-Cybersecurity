from __future__ import annotations

import sys
from pathlib import Path
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.qiskit_compat import build_feature_map, build_ansatz

ART=ROOT/"artifacts"
ART.mkdir(parents=True,exist_ok=True)

def render(kind, ent, filename):
    fm=build_feature_map(kind,4,1,ent or "linear")
    ansatz=build_ansatz(4,1,"reverse_linear")
    circuit=fm.compose(ansatz)
    txt=str(circuit)
    (ART/f"{filename}.txt").write_text(txt,encoding="utf-8")
    try:
        fig=circuit.draw("mpl")
        fig.savefig(ART/f"{filename}.png",bbox_inches="tight")
        plt.close(fig)
    except Exception as exc:
        print(f"PNG render fallback for {filename}: {exc}")

if __name__=="__main__":
    render("zz","linear","circuit_zz_linear")
    render("z",None,"circuit_z_none")
