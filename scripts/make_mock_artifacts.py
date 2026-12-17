from __future__ import annotations

import json
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "artifacts"
ART.mkdir(parents=True, exist_ok=True)

def main():
    rng=np.random.default_rng(123)
    runs=[]
    for family,variant in [("rf_full","full"),("rf_4f","4f"),("lr_full","full"),("lr_4f","4f"),("vqc","zz_linear"),("vqc","z_none")]:
        for seed in [0,1,2]:
            for n in [50,150,300]:
                runs.append({
                    "run_id":f"{family}_{variant}_n{n}_s{seed}","model_family":family,"variant":variant,
                    "n_train":n,"seed":seed,"is_primary":n==300 and seed==0,
                    "metrics":{"macro_f1":0.75+rng.normal(0,.02),"precision_macro":0.74+rng.normal(0,.02),
                               "attack_precision":0.78+rng.normal(0,.02),"attack_recall":0.72+rng.normal(0,.03),
                               "fpr":0.18+rng.normal(0,.02),"accuracy":0.76+rng.normal(0,.02)},
                    "confusion_matrix":[[220,30],[45,205]],
                    "per_family_recall":{"DoS":.82,"Probe":.70,"R2L":.40,"U2R":.20},
                    "recall_seen_attacks":.74,"recall_unseen_attacks":.31,"n_unseen_attacks_in_test":64,
                    "cost":{"train_time_s":12.0,"infer_ms_per_sample":0.8,"n_fn_evals":80,
                            "circuit":{"num_qubits":4,"depth":12,"size":20,"count_ops":{"cx":8},
                                       "n_feature_params":4,"n_trainable_params":8}},
                    "loss_history":[0.7-0.003*i+rng.normal(0,.01) for i in range(100)]
                })
    result={
        "schema_version":"1.0","generated_at":"2026-12-18T14:03:11+05:30",
        "environment":{"python":"3.11","qiskit":"mock","qiskit_machine_learning":"mock","sklearn":"mock",
                       "sampler_mode":"v1_exact","shots":None,"optimizer":"COBYLA","maxiter":100,
                       "cpu":"mock","seeds":[0,1,2]},
        "data":{"source":"nsl-kdd","train_pool_rows":125673,"val_rows":300,"test_eval_rows":500,
                "selected_features":["src_bytes","dst_bytes","serror_rate","count"],
                "mi_scores":{"src_bytes":.31},"mi_redundancy_threshold":.9,
                "test_class_counts":{"normal":250,"attack":250}},
        "runs":runs,
        "aggregates":[],"primary_run_ids":{"rf_full":"rf_full_full_n300_s0","rf_4f":"rf_4f_4f_n300_s0",
                                          "lr_full":"lr_full_full_n300_s0","vqc":"vqc_zz_linear_n300_s0"},
        "disagreement_analysis":{"n_test":500,"rf_total_errors":75,"k_flagged":40,"flag_rate":.08,
                                 "among_disagreements":{"rf_right_vqc_wrong":12,"vqc_right_rf_wrong":18},
                                 "triage_comparison":[
                                     {"method":"rf_vs_vqc","flagged":40,"rf_errors_caught":18,"coverage":.24,"review_yield":.45},
                                     {"method":"rf_vs_lr","flagged":40,"rf_errors_caught":12,"coverage":.16,"review_yield":.30},
                                     {"method":"rf_vs_rf4f","flagged":40,"rf_errors_caught":14,"coverage":.19,"review_yield":.35},
                                     {"method":"rf_low_confidence_k","flagged":40,"rf_errors_caught":15,"coverage":.20,"review_yield":.375},
                                     {"method":"random_k_expected","flagged":40,"rf_errors_caught":6,"coverage":.08,"review_yield":.15}]},
        "notes":["mock artifacts"]
    }
    (ART/"experiment_results.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    rows=[]
    for i in range(500):
        y=int(i%2)
        rf=int(rng.random()<(.75 if y==1 else .20))
        vqc=int(rng.random()<(.70 if y==1 else .25))
        disagreement=rf!=vqc
        rf_p=float(rng.random())
        vqc_p=float(rng.random())
        rows.append({
            "record_id":f"T{i:06d}","y_true":y,"attack_name":"normal" if y==0 else ["neptune","portsweep","guess_passwd"][i%3],
            "attack_family":"normal" if y==0 else ["DoS","Probe","R2L"][i%3],"attack_seen_in_train":i%7!=0,
            "feat_1":float(rng.random()*10),"feat_2":float(rng.random()*10),"feat_3":float(rng.random()),
            "feat_4":float(rng.random()*100),"feat_1_z":float(rng.normal()),"feat_2_z":float(rng.normal()),
            "feat_3_z":float(rng.normal()),"feat_4_z":float(rng.normal()),"mean_abs_z":float(rng.random()*2),
            "rf_full_pred":rf,"rf_4f_pred":int(rng.random()<.5),"lr_full_pred":int(rng.random()<.5),
            "lr_4f_pred":int(rng.random()<.5),"vqc_pred":vqc,"rf_full_proba":rf_p,"rf_4f_proba":float(rng.random()),
            "lr_full_proba":float(rng.random()),"lr_4f_proba":float(rng.random()),"vqc_proba":vqc_p,
            "disagreement":disagreement,"disagreement_type":"rf_attack_vqc_normal" if rf==1 and vqc==0 else ("rf_normal_vqc_attack" if rf==0 and vqc==1 else "none"),
            "disagree_rf4f_vqc":bool(rng.random()<.2),"disagree_rf_lr":bool(rng.random()<.2),
            "rf_full_correct":rf==y,"vqc_correct":vqc==y,
            "priority":float(rng.random()),"rank":i+1
        })
    df=pd.DataFrame(rows)
    df=df.sort_values("priority",ascending=False).reset_index(drop=True)
    df["rank"]=np.arange(1,len(df)+1)
    df.to_csv(ART/"test_predictions.csv",index=False)
    print("Mock artifacts created")

if __name__=="__main__":
    main()
