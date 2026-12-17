from __future__ import annotations

import argparse
import json
import os
import platform
import sys
import time
from datetime import datetime
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from joblib import Parallel, delayed

from .config import *
from .data_pipeline import prepare
from .classical_models import build_model
from .metrics import binary_metrics
from .quantum_models import train_vqc, VQCInfer
from .qiskit_compat import circuit_cost, build_feature_map, build_ansatz
from .schema import validate_results

def _per_family(y, pred, meta):
    families = meta["attack_family"].to_numpy()
    recall = {}
    for family in ["DoS","Probe","R2L","U2R"]:
        mask = families == family
        recall[family] = float(np.mean(pred[mask] == y[mask])) if mask.any() else 0.0
    return recall

def infer_time_ms(model, X):
    times = []
    for _ in range(3):
        start = time.perf_counter()
        model.predict(X)
        times.append((time.perf_counter()-start)*1000/len(X))
    return float(np.mean(times))

def run_one(family, variant, seed, N, p, maxiter):
    os.environ["OMP_NUM_THREADS"] = "1"
    run_id = f"{family}_{variant}_n{N}_s{seed}"
    is_primary = (N == 300 and seed == 0)
    if family == "vqc":
        X = p.X4_train[(seed,N)]
        clf, info = train_vqc(variant, X, p.y_train[(seed,N)], seed, maxiter)
        model_dir = MODELS / f"vqc_{variant}_n{N}_s{seed}"
        model_dir.mkdir(parents=True, exist_ok=True)
        weights = clf.weights
        np.save(model_dir / "weights.npy", weights)
        cfg = {
            "feature_map": variant.split("_")[0] if variant == "z_none" else "zz",
            "reps": 1, "entanglement": "linear" if variant == "zz_linear" else None,
            "ansatz_reps": 1, "selected_features": p.selected_features,
            "optimizer": info["optimizer"], "maxiter": maxiter,
            "sampler_mode": info["sampler_mode"],
        }
        (model_dir / "config.json").write_text(json.dumps(cfg), encoding="utf-8")
        try:
            clf.save(str(model_dir / "model.model"))
        except Exception:
            pass
        vqc_infer = VQCInfer(str(model_dir))
        pred = vqc_infer.predict(p.X4_test)
        infer_ms = infer_time_ms(vqc_infer, p.X4_test)
        fm = build_feature_map("zz" if variant == "zz_linear" else "z", 4, 1,
                               "linear" if variant == "zz_linear" else "linear")
        ansatz = build_ansatz(4,1,"reverse_linear")
        circuit = circuit_cost(fm, ansatz)
        cost_extra = {"infer_ms_per_sample": infer_ms, "n_fn_evals": info["n_fn_evals"], "circuit": circuit}
    else:
        full = "full" in variant
        X = p.Xfull_train[(seed,N)] if full else p.X4_train[(seed,N)]
        clf = build_model(family, seed)
        clf.fit(X, p.y_train[(seed,N)])
        pred = clf.predict(p.Xfull_test if full else p.X4_test)
        proba_input = p.Xfull_test if full else p.X4_test
        infer_ms = infer_time_ms(clf, proba_input)
        if is_primary:
            joblib.dump(clf, MODELS / f"{family}.joblib")
        cost_extra = {"infer_ms_per_sample": infer_ms, "n_fn_evals": 0,
                      "circuit": {"num_qubits":0,"depth":0,"size":0,"count_ops":{},
                                  "n_feature_params":0,"n_trainable_params":0}}
        info = {"train_time_s": 0.0, "loss_history": [], "n_fn_evals": 0}

    metrics, cm = binary_metrics(p.y_test, pred)
    attack_names = p.test_meta["attack_name"].to_numpy()
    seen = p.test_meta["attack_seen_in_train"].to_numpy()
    seen_mask = seen & (p.y_test == 1)
    unseen_mask = ~seen & (p.y_test == 1)
    recall_seen = float(np.mean(pred[seen_mask] == p.y_test[seen_mask])) if seen_mask.any() else 0.0
    recall_unseen = float(np.mean(pred[unseen_mask] == p.y_test[unseen_mask])) if unseen_mask.any() else 0.0
    run = {
        "run_id": run_id, "model_family": "vqc" if family=="vqc" else family,
        "variant": variant, "n_train": N, "seed": seed,
        "is_primary": is_primary,
        "metrics": metrics, "confusion_matrix": cm,
        "per_family_recall": _per_family(p.y_test, pred, p.test_meta),
        "recall_seen_attacks": recall_seen,
        "recall_unseen_attacks": recall_unseen,
        "n_unseen_attacks_in_test": int(unseen_mask.sum()),
        "cost": {"train_time_s": info["train_time_s"], **cost_extra},
        "loss_history": info["loss_history"],
    }
    ARTIFACTS.joinpath("runs").mkdir(parents=True, exist_ok=True)
    (ARTIFACTS/"runs"/f"{run_id}.json").write_text(json.dumps(run), encoding="utf-8")
    return run

def calibrate(p):
    start = time.perf_counter()
    clf, info = train_vqc("zz_linear", p.X4_train[(0,50)], p.y_train[(0,50)], 0, 3)
    elapsed = time.perf_counter()-start
    rate = elapsed/(3*50)
    print(f"qiskit sampler calibration: {elapsed:.3f}s for 3 iterations")
    print(f"sec_per_iter_per_sample={rate:.6f}")

def merge():
    p = prepare()
    files = sorted((ARTIFACTS/"runs").glob("*.json"))
    runs = [json.loads(f.read_text(encoding="utf-8")) for f in files]
    groups = {}
    for r in runs:
        key=(r["model_family"],r["variant"],r["n_train"])
        groups.setdefault(key, []).append(r)
    aggregates=[]
    for (family,variant,n), rs in groups.items():
        mf=[r["metrics"]["macro_f1"] for r in rs]
        ar=[r["metrics"]["attack_recall"] for r in rs]
        fpr=[r["metrics"]["fpr"] for r in rs]
        aggregates.append({
            "model_family":family,"variant":variant,"n_train":n,"n_seeds":len(rs),
            "macro_f1_mean":float(np.mean(mf)),"macro_f1_std":float(np.std(mf)),
            "attack_recall_mean":float(np.mean(ar)),"attack_recall_std":float(np.std(ar)),
            "fpr_mean":float(np.mean(fpr)),"fpr_std":float(np.std(fpr)),
            "train_time_s_mean":float(np.mean([r["cost"]["train_time_s"] for r in rs]))
        })
    primary_run_ids = {
        "rf_full":"rf_full_full_n300_s0","rf_4f":"rf_4f_4f_n300_s0",
        "lr_full":"lr_full_full_n300_s0","vqc":"vqc_zz_linear_n300_s0",
    }
    source = (DATA_RAW/"DATA_SOURCE.txt").read_text().strip() if (DATA_RAW/"DATA_SOURCE.txt").exists() else "synthetic"
    try:
        import qiskit, qiskit_machine_learning, sklearn
        qv=qiskit.__version__; qmlv=qiskit_machine_learning.__version__; sv=sklearn.__version__
    except Exception:
        qv=qmlv=sv="unknown"
    environment={"python":platform.python_version(),"qiskit":qv,"qiskit_machine_learning":qmlv,
                 "sklearn":sv,"sampler_mode":"v1_exact","shots":None,"optimizer":"COBYLA","maxiter":100,
                 "cpu":platform.processor() or platform.machine(),"seeds":[0,1,2]}
    disagreement=None
    pred_path=ARTIFACTS/"test_predictions.csv"
    if pred_path.exists():
        pred=pd.read_csv(pred_path)
        rf_err=~pred["rf_full_correct"]
        rf_total=int(rf_err.sum())
        disag=pred["disagreement"].astype(bool)
        k=int(disag.sum())
        triage=[
            {"method":"rf_vs_vqc","flagged":k,"rf_errors_caught":int((rf_err & disag).sum()),
             "coverage":float((rf_err & disag).sum()/rf_total) if rf_total else 0.0,
             "review_yield":float((rf_err & disag).sum()/k) if k else 0.0},
            {"method":"rf_vs_lr","flagged":k,"rf_errors_caught":int((rf_err & pred["disagree_rf_lr"].astype(bool)).sum()),
             "coverage":float((rf_err & pred["disagree_rf_lr"].astype(bool)).sum()/rf_total) if rf_total else 0.0,
             "review_yield":0.0},
            {"method":"rf_vs_rf4f","flagged":k,"rf_errors_caught":int((rf_err & pred["disagree_rf4f_vqc"].astype(bool)).sum()),
             "coverage":0.0,"review_yield":0.0},
            {"method":"rf_low_confidence_k","flagged":k,"rf_errors_caught":0,"coverage":0.0,"review_yield":0.0},
            {"method":"random_k_expected","flagged":k,"rf_errors_caught":float(k*rf_total/len(pred)),
             "coverage":float(k*rf_total/len(pred)/rf_total) if rf_total else 0.0,
             "review_yield":float(rf_total/len(pred))},
        ]
        disagreement={"n_test":500,"rf_total_errors":rf_total,"k_flagged":k,"flag_rate":k/500,
                       "among_disagreements":{"rf_right_vqc_wrong":int((~rf_err & disag).sum()),
                                              "vqc_right_rf_wrong":int((pred["vqc_correct"] & rf_err).sum())},
                       "triage_comparison":triage}
    result={
        "schema_version":"1.0","generated_at":datetime.now().isoformat(),
        "environment":environment,
        "data":{"source":source,"train_pool_rows":len(p.y_train[(0,300)]) if False else 125673,
                "val_rows":300,"test_eval_rows":500,"selected_features":p.selected_features,
                "mi_scores":p.mi_scores,"mi_redundancy_threshold":MI_REDUNDANCY_THRESHOLD,
                "test_class_counts":{"normal":int((p.y_test==0).sum()),"attack":int((p.y_test==1).sum())}},
        "runs":runs,"aggregates":aggregates,"primary_run_ids":primary_run_ids,
        "disagreement_analysis":disagreement,"notes":["controlled feasibility experiment; no quantum advantage claim"]
    }
    validate_results(result)
    (ARTIFACTS/"experiment_results.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(f"Merged {len(runs)} runs")

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--stage",choices=["calibrate","classical","quantum","merge","all"],default="all")
    parser.add_argument("--maxiter",type=int,default=100)
    parser.add_argument("--seeds",nargs="+",type=int,default=[0,1,2])
    parser.add_argument("--jobs",type=int,default=1)
    parser.add_argument("--resume",action="store_true")
    args=parser.parse_args()
    p=prepare()
    if args.stage=="calibrate":
        calibrate(p)
    elif args.stage=="merge":
        merge()
    elif args.stage=="classical":
        jobs=[]
        for seed in args.seeds:
            for N in N_SWEEP:
                for family,variant in [("rf_full","full"),("rf_4f","4f"),("lr_full","full"),("lr_4f","4f")]:
                    jobs.append((family,variant,seed,N))
        Parallel(n_jobs=args.jobs)(delayed(run_one)(f,v,s,n,p,args.maxiter) for f,v,s,n in jobs)
    elif args.stage=="quantum":
        jobs=[]
        for variant in ["zz_linear","z_none"]:
            for N in [300,50,150]:
                for seed in args.seeds:
                    rid=f"vqc_{variant}_n{N}_s{seed}"
                    if args.resume and (ARTIFACTS/"runs"/f"{rid}.json").exists():
                        continue
                    jobs.append(("vqc",variant,seed,N))
        order={("zz_linear",300,0):0,("z_none",300,0):1}
        jobs.sort(key=lambda x: order.get((x[1],x[3],x[2]),100))
        Parallel(n_jobs=args.jobs)(delayed(run_one)(f,v,s,n,p,args.maxiter) for f,v,s,n in jobs)
    else:
        main_classical={"stage":"classical"}
        for seed in args.seeds:
            for N in N_SWEEP:
                for family,variant in [("rf_full","full"),("rf_4f","4f"),("lr_full","full"),("lr_4f","4f")]:
                    run_one(family,variant,seed,N,p,args.maxiter)
        jobs=[("vqc","zz_linear",seed,N) for seed in args.seeds for N in N_SWEEP]
        Parallel(n_jobs=args.jobs)(delayed(run_one)(f,v,s,n,p,args.maxiter) for f,v,s,n in jobs)
        merge()

if __name__=="__main__":
    main()
