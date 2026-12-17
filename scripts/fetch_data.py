from __future__ import annotations

import sys
from pathlib import Path
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.config import COLUMNS_43, DATA_RAW

MIRRORS = [
    "https://raw.githubusercontent.com/defcom17/NSL_KDD/master/{name}",
    "https://raw.githubusercontent.com/jmnwong/NSL-KDD-Dataset/master/{name}",
]

def valid(path: Path, expected: int) -> bool:
    if not path.exists():
        return False
    try:
        df = pd.read_csv(path, header=None)
        return df.shape[1] == 43 and abs(len(df) - expected) <= 50
    except Exception:
        return False

def main():
    DATA_RAW.mkdir(parents=True, exist_ok=True)
    train = DATA_RAW / "KDDTrain+.txt"
    test = DATA_RAW / "KDDTest+.txt"
    if valid(train, 125973) and valid(test, 22544):
        (DATA_RAW / "DATA_SOURCE.txt").write_text("nsl-kdd", encoding="utf-8")
        print("Using existing NSL-KDD data")
        return
    for mirror in MIRRORS:
        try:
            train_url = mirror.format(name="KDDTrain%2B.txt")
            test_url = mirror.format(name="KDDTest%2B.txt")
            train_text = requests.get(train_url, timeout=20).text
            test_text = requests.get(test_url, timeout=20).text
            if len(train_text) > 1000000 and len(test_text) > 100000:
                (DATA_RAW / "KDDTrain+.txt").write_text(train_text, encoding="utf-8")
                (DATA_RAW / "KDDTest+.txt").write_text(test_text, encoding="utf-8")
                if valid(train, 125973) and valid(test, 22544):
                    (DATA_RAW / "DATA_SOURCE.txt").write_text("nsl-kdd", encoding="utf-8")
                    print("Downloaded NSL-KDD data")
                    return
        except Exception:
            continue
    print("Data unavailable; generating schema-compatible synthetic fallback")
    import subprocess
    subprocess.run([sys.executable, str(ROOT / "scripts" / "make_synthetic_nslkdd.py")], check=True)

if __name__ == "__main__":
    main()
