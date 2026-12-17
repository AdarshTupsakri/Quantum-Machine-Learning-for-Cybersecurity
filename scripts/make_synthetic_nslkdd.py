from __future__ import annotations

import numpy as np
import pandas as pd
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.config import COLUMNS_43, COLUMNS_41, DATA_RAW

def generate(n_rows: int, seed: int, test: bool = False) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    attack = rng.random(n_rows) < (0.46 if not test else 0.42)
    rows = {c: np.zeros(n_rows) for c in COLUMNS_41}
    rows["protocol_type"] = rng.choice(["tcp", "udp", "icmp"], n_rows, p=[0.75, 0.18, 0.07])
    rows["service"] = rng.choice(["http", "private", "ftp", "smtp", "domain_u", "other"], n_rows)
    rows["flag"] = rng.choice(["SF", "S0", "REJ", "RSTO", "RSTR"], n_rows, p=[0.65, 0.15, 0.12, 0.05, 0.03])
    shift = 1.25 if test else 1.0
    rows["duration"] = rng.lognormal(1.0, 1.2, n_rows) * shift
    rows["src_bytes"] = rng.lognormal(6.0 + attack * 1.4, 1.7, n_rows) * shift
    rows["dst_bytes"] = rng.lognormal(6.5 - attack * 0.3, 1.8, n_rows)
    rows["count"] = np.clip(rng.poisson(20 + attack * 55, n_rows), 0, None)
    rows["serror_rate"] = np.clip(rng.beta(2, 8 + attack * 2, n_rows) * (1.8 if attack else 1.0), 0, 1)
    rows["srv_serror_rate"] = np.clip(rows["serror_rate"] + rng.normal(0, 0.05, n_rows), 0, 1)
    rows["same_srv_rate"] = rng.beta(7 - attack * 3, 2 + attack * 2, n_rows)
    rows["logged_in"] = rng.binomial(1, 0.55 - attack * 0.28)
    rows["num_failed_logins"] = rng.poisson(0.2 + attack * 0.8, n_rows)
    rows["root_shell"] = rng.binomial(1, 0.02 + attack * 0.12)
    rows["su_attempted"] = rng.binomial(1, 0.01 + attack * 0.08)
    rows["is_guest_login"] = rng.binomial(1, 0.01 + attack * 0.10)
    rows["num_compromised"] = rng.poisson(attack * 1.5, n_rows)
    df = pd.DataFrame(rows)
    for c in COLUMNS_41:
        if c not in df:
            df[c] = rng.normal(0, 1, n_rows)
    attack_names = rng.choice(["neptune","smurf","portsweep","guess_passwd","buffer_overflow"], n_rows,
                              p=[0.45,0.25,0.15,0.10,0.05])
    df["attack_name"] = np.where(attack, attack_names, "normal")
    df["difficulty"] = rng.integers(0, 21, n_rows)
    return df[COLUMNS_43]

def main():
    DATA_RAW.mkdir(parents=True, exist_ok=True)
    generate(125973, 42, False).to_csv(DATA_RAW / "KDDTrain+.txt", index=False, header=False)
    generate(22544, 43, True).to_csv(DATA_RAW / "KDDTest+.txt", index=False, header=False)
    (DATA_RAW / "DATA_SOURCE.txt").write_text("synthetic", encoding="utf-8")

if __name__ == "__main__":
    main()
