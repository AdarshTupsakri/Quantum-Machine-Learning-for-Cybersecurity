from __future__ import annotations

import json
import sys
from pathlib import Path
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.config import COLUMNS_41
ART=ROOT/"artifacts"

def first(pred, mask):
    matches=pred[mask].sort_values(["priority","record_id"],ascending=[False,True])
    return None if matches.empty else matches.iloc[0]

def main():
    pred=pd.read_csv(ART/"test_predictions.csv")
    scenarios=[]
    s1=first(pred,(pred["vqc_correct"]==True)&(pred["rf_full_correct"]==False))
    s2=first(pred,(pred["rf_full_correct"]==True)&(pred["vqc_correct"]==False))
    s3=first(pred,(pred["attack_seen_in_train"]==False)&(pred["rf_full_correct"]==True)&(pred["vqc_correct"]==True))
    if s3 is None:
        s3=first(pred,pred["attack_seen_in_train"]==False)
    for ident,title,row,why in [
        ("S1","Quantum caught what RF missed",s1,"The VQC was correct while the RF-full prediction was wrong."),
        ("S2","RF right, VQC wrong",s2,"This counter-example shows why model disagreement needs human review."),
        ("S3","Novel attack",s3,"A test attack name not seen in the training pool."),
    ]:
        if row is not None:
            scenarios.append({"id":ident,"title":title,"record_id":row["record_id"],"why":why,"illustrative":True})
    (ART/"scenarios.json").write_text(json.dumps(scenarios,indent=2),encoding="utf-8")
    test_path=ROOT/"data"/"processed"/"test_eval_500.csv"
    if test_path.exists():
        test=pd.read_csv(test_path)
        sample=test[COLUMNS_41].head(20)
        sample.to_csv(ROOT/"data"/"samples"/"sample_traffic.csv",index=False)
    print(json.dumps(scenarios,indent=2))

if __name__=="__main__":
    main()
