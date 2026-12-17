from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.inference import load_bundle, predict_frame, explain_record
from src.data_pipeline import load_prepared
from src.config import COLUMNS_41

ROOT = Path(__file__).resolve().parent
ART = ROOT / "artifacts"

st.set_page_config(layout="wide", page_title="Q-Sentinel")
px.defaults.template = "plotly_dark"

@st.cache_data
def load_results():
    return json.loads((ART / "experiment_results.json").read_text(encoding="utf-8"))

@st.cache_data
def load_predictions():
    return pd.read_csv(ART / "test_predictions.csv")

@st.cache_resource
def load_models():
    try:
        return load_bundle()
    except Exception:
        return None

def read_uploaded_csv(uploaded):
    try:
        headered = pd.read_csv(uploaded)
        uploaded.seek(0)
    except Exception:
        headered = pd.DataFrame()

    if set(COLUMNS_41).issubset(headered.columns):
        raw = headered[COLUMNS_41].copy()
    elif len(headered.columns) == 41:
        raw = headered.copy()
        raw.columns = COLUMNS_41
    else:
        uploaded.seek(0)
        raw = pd.read_csv(uploaded, header=None)
        if raw.shape[1] == 43:
            raw = raw.iloc[:, :41]
        elif raw.shape[1] > 41:
            raw = raw.iloc[:, :41]
        if raw.shape[1] == 41:
            raw.columns = COLUMNS_41
        else:
            raise ValueError("Expected 41 NSL-KDD feature columns")
    return raw

results = load_results()
predictions = load_predictions()
source = results["data"]["source"]

st.title("Q-Sentinel")
if source == "synthetic":
    st.error("SYNTHETIC DATA - not valid for research claims")
st.caption("Noiseless simulator · 4 features · N≤300 · single 500-row test sample. Results indicate complementary behavior, not quantum advantage.")
st.markdown(
    "**How it works:** NSL-KDD traffic → leakage-free preprocessing → "
    "4 selected features → RF/LR + 4-qubit VQC → disagreement-ranked analyst queue"
)

tab1, tab2, tab3 = st.tabs(["Threat Detection & Disagreement Triage", "Classical vs Quantum Benchmarks", "Quantum Behaviour Lab"])

with tab1:
    st.subheader("Threat Detection & Disagreement Triage")
    source_choice = st.sidebar.radio("Data source", ["Test batch (500)", "Upload CSV"])
    df = predictions.copy()
    scenarios_path = ART / "scenarios.json"
    if scenarios_path.exists():
        scenarios = json.loads(scenarios_path.read_text(encoding="utf-8"))
        if scenarios:
            st.sidebar.markdown("### Demo scenarios")
            for scenario in scenarios:
                if st.sidebar.button(scenario["title"], key=f"scenario_{scenario['id']}"):
                    st.session_state["selected_record"] = scenario["record_id"]
    if source_choice == "Upload CSV":
        uploaded = st.sidebar.file_uploader("Upload NSL-KDD CSV", type=["csv","txt"])
        if uploaded:
            try:
                raw = read_uploaded_csv(uploaded)
            except Exception as exc:
                st.error(f"Could not read uploaded CSV: {exc}")
                raw = None
            if raw is not None:
                if len(raw) > 500:
                    st.warning("More than 500 rows; the first 500 rows were used.")
                    raw = raw.head(500)
                bundle = load_models()
                if bundle is not None:
                    df = predict_frame(raw, bundle)
                else:
                    st.info("Primary model files are not available yet. Showing the test-batch view.")
                    df = predictions.head(len(raw)).copy()
        else:
            st.info("Upload a CSV to run live inference.")

    disagree_only = st.sidebar.checkbox("Disagreement only")
    dtype = st.sidebar.selectbox("Disagreement type", ["all","none","rf_attack_vqc_normal","rf_normal_vqc_attack"])
    family = st.sidebar.selectbox("Attack family", ["all"] + sorted(df["attack_family"].dropna().astype(str).unique()))
    min_priority = st.sidebar.slider("Minimum priority", 0.0, 1.0, 0.0)
    filtered = df[df["priority"] >= min_priority]
    if disagree_only:
        filtered = filtered[filtered["disagreement"]]
    if dtype != "all":
        filtered = filtered[filtered["disagreement_type"] == dtype]
    if family != "all":
        filtered = filtered[filtered["attack_family"] == family]

    da = results.get("disagreement_analysis", {})
    c1,c2,c3,c4 = st.columns(4)
    c1.metric("Total Scanned", len(df))
    c2.metric("Flagged Attacks", int(((df["vqc_pred"]==1)|(df["rf_full_pred"]==1)).sum()))
    c3.metric("Model Disagreements", int(df["disagreement"].sum()))
    rf_errors = int((~df["rf_full_correct"].eq(True)).sum()) if "rf_full_correct" in df else 0
    surfaced = int((df["disagreement"] & df["rf_full_correct"].eq(False)).sum()) if "rf_full_correct" in df else 0
    coverage = surfaced / rf_errors if rf_errors else 0.0
    c4.metric("RF Errors Surfaced", f"{coverage:.1%}")

    st.markdown("### Investigation Queue")
    queue_cols = ["rank","record_id","attack_family","y_true","priority","rf_full_pred","vqc_pred","disagreement","disagreement_type"]
    queue_cols = [c for c in queue_cols if c in filtered.columns]
    st.dataframe(filtered.sort_values("rank")[queue_cols].style.apply(
        lambda r: ["background-color: #3a1f1f" if r["disagreement"] else "" for _ in r], axis=1),
        use_container_width=True, height=320)

    if not filtered.empty:
        record_ids = filtered["record_id"].tolist()
        requested_id = st.session_state.get("selected_record")
        default_index = record_ids.index(requested_id) if requested_id in record_ids else 0
        selected_id = st.selectbox("Selected record", record_ids, index=default_index)
        st.session_state["selected_record"] = selected_id
        row = filtered[filtered["record_id"] == selected_id].iloc[0]
        st.markdown("### Single-Packet Deep Inspector")
        left,right = st.columns([1,1])
        zcols=[f"feat_{i}_z" for i in range(1,5)]
        if all(c in row.index for c in zcols):
            names=[f"feat_{i}" for i in range(1,5)]
            zfig=go.Figure(go.Bar(x=[row[c] for c in zcols], y=names, orientation="h"))
            zfig.update_layout(template="plotly_dark", title="Selected-feature deviations")
            left.plotly_chart(zfig, use_container_width=True)
        prob_cols={"RF-full":"rf_full_proba","RF-4f":"rf_4f_proba","LR-full":"lr_full_proba","LR-4f":"lr_4f_proba","VQC":"vqc_proba"}
        prob_cols={k:v for k,v in prob_cols.items() if v in row.index}
        pfig=go.Figure(go.Bar(x=list(prob_cols.keys()),y=[float(row[v]) for v in prob_cols.values()]))
        pfig.update_layout(template="plotly_dark",title="Attack probability",yaxis_range=[0,1])
        right.plotly_chart(pfig, use_container_width=True)
        bundle=load_models()
        if bundle is not None:
            explanation=explain_record(row,bundle)["sentence"]
        else:
            explanation=f"RF (full features) says {'ATTACK' if row['rf_full_pred']==1 else 'NORMAL'}; VQC says {'ATTACK' if row['vqc_pred']==1 else 'NORMAL'}."
        st.info(explanation)
        if pd.notna(row.get("y_true",np.nan)):
            st.success("Ground truth: " + ("ATTACK" if row["y_true"]==1 else "NORMAL"))
        if st.button("Re-run VQC live") and bundle is not None:
            try:
                prepared = load_prepared()
                test_index = prepared.test_meta.index[
                    prepared.test_meta["record_id"].astype(str) == str(selected_id)
                ]
                if len(test_index) == 1:
                    position = prepared.test_meta.index.get_loc(test_index[0])
                    probability = float(bundle.vqc.predict_proba_attack(
                        prepared.X4_test[position:position + 1]
                    )[0])
                    prediction = int(probability >= 0.5)
                    st.success(
                        f"Live statevector result: {'ATTACK' if prediction == 1 else 'NORMAL'} "
                        f"(P(attack)={probability:.3f})"
                    )
                else:
                    st.warning("Live rerun is available for test-batch records.")
            except Exception as exc:
                st.warning(f"Live rerun unavailable: {exc}")

with tab2:
    st.subheader("Classical vs Quantum Benchmarks")
    prim={}
    run_map={r["run_id"]:r for r in results["runs"]}
    for label,rid in results["primary_run_ids"].items():
        r=run_map.get(rid)
        if r:
            prim[label]=r["metrics"]
    if prim:
        table=pd.DataFrame({
            "Model":list(prim.keys()),
            "Macro-F1":[v["macro_f1"] for v in prim.values()],
            "Precision(macro)":[v["precision_macro"] for v in prim.values()],
            "Attack Recall":[v["attack_recall"] for v in prim.values()],
            "FPR":[v["fpr"] for v in prim.values()],
        })
        st.dataframe(table,use_container_width=True)
        recall_rows=[]
        for label,rid in results["primary_run_ids"].items():
            r=run_map.get(rid)
            if r:
                recall_rows.append({
                    "Model":label,
                    "Seen attack recall":r["recall_seen_attacks"],
                    "Unseen attack recall":r["recall_unseen_attacks"],
                })
        if recall_rows:
            st.markdown("### Previously unseen attacks")
            st.dataframe(pd.DataFrame(recall_rows),use_container_width=True)
        melt=table.melt(id_vars="Model",var_name="Metric",value_name="Value")
        fig=px.bar(melt,x="Metric",y="Value",color="Model",barmode="group")
        st.plotly_chart(fig,use_container_width=True)

        heat_rows=[]
        for label,rid in results["primary_run_ids"].items():
            r=run_map.get(rid)
            if r:
                heat_rows.append((label,r["confusion_matrix"]))
        cols=st.columns(2)
        for i,(label,cm) in enumerate(heat_rows):
            fig=px.imshow(cm,text_auto=True,labels={"x":"Predicted","y":"Actual"},x=["normal","attack"],y=["normal","attack"],title=label)
            cols[i%2].plotly_chart(fig,use_container_width=True)
    st.caption("RF(4f) is the apples-to-apples comparator for VQC; RF(full) shows what the extra features buy.")

with tab3:
    st.subheader("Quantum Behaviour Lab")
    circuit_png=ART/"circuit_zz_linear.png"
    if circuit_png.exists():
        st.image(str(circuit_png),caption="ZZ linear feature map + RealAmplitudes")
    else:
        circuit_txt=ART/"circuit_zz_linear.txt"
        st.code(circuit_txt.read_text() if circuit_txt.exists() else "Circuit pending")

    runs=results["runs"]
    expa=[r for r in runs if r["variant"] in ("zz_linear","z_none") and r["n_train"]==300]
    if expa:
        vals=pd.DataFrame([{"Variant":r["variant"],"Macro-F1":r["metrics"]["macro_f1"]} for r in expa])
        st.plotly_chart(px.bar(vals,x="Variant",y="Macro-F1"),use_container_width=True)
    else:
        st.info("Exp A pending")
    st.caption("Known confound: z_none removes entanglement from the feature map only; the RealAmplitudes ansatz still contains CX gates.")

    families=["rf_full","rf_4f","lr_full","lr_4f","vqc"]
    learning=[]
    for r in runs:
        if r["model_family"] in families:
            learning.append({"Family":r["model_family"],"N":r["n_train"],"Macro-F1":r["metrics"]["macro_f1"]})
    if learning:
        st.plotly_chart(px.line(pd.DataFrame(learning),x="N",y="Macro-F1",color="Family"),use_container_width=True)
    else:
        st.info("Exp B pending")

    st.markdown("### Exp C - Cost")
    cost_rows=[]
    for r in runs:
        if r["n_train"]==300:
            cost_rows.append({"Model":r["run_id"],"Train s":round(r["cost"]["train_time_s"],3),
                              "Infer ms/sample":round(r["cost"]["infer_ms_per_sample"],3),
                              "Depth":r["cost"]["circuit"]["depth"],"Gate count":r["cost"]["circuit"]["size"],
                              "Params":r["cost"]["circuit"]["n_trainable_params"],"Evals":r["cost"]["n_fn_evals"]})
    st.dataframe(pd.DataFrame(cost_rows),use_container_width=True)

    da=results.get("disagreement_analysis")
    if da:
        st.markdown("### Exp D - Workload-matched triage")
        tri=da["triage_comparison"]
        tri_df=pd.DataFrame(tri)
        st.plotly_chart(px.bar(tri_df,x="method",y="coverage"),use_container_width=True)
        methods={r["method"]:r for r in tri}
        rv=methods.get("rf_vs_vqc",{}).get("coverage",0)
        lc=methods.get("rf_low_confidence_k",{}).get("coverage",0)
        st.info("Disagreement coverage is " + ("comparable to or lower than" if rv<=lc else "higher than") +
                f" RF low-confidence triage ({rv:.1%} vs {lc:.1%}).")
    primary=[r for r in runs if r["run_id"]=="vqc_zz_linear_n300_s0"]
    if primary and primary[0]["loss_history"]:
        st.plotly_chart(px.line(y=primary[0]["loss_history"],title="Primary VQC Loss Curve"),use_container_width=True)
