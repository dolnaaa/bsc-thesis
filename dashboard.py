import os
import time
import pandas as pd
import streamlit as st

MODEL_FILES = {
    "rf": "logs/pred_rf.csv",
    "lr": "logs/pred_lr.csv",
    "xgb": "logs/pred_xgb.csv",
    "lstm": "logs/pred_lstm.csv",
}

WINDOW_MINUTES = 2

st.set_page_config(page_title="DDOS Detection Dashboard", layout="wide")
st.title("DDOS Detection Dashboard")

selected = []
for m in MODEL_FILES:
    if st.sidebar.checkbox(m, value=True):
        selected.append(m)

frames = []
for m in selected:
    path = MODEL_FILES[m]
    if os.path.exists(path):
        df = pd.read_csv(path)
        if not df.empty and {"t_end", "score", "pred"}.issubset(df.columns):
            df["model"] = m
            frames.append(df)

if not frames:
    st.write("No prediction data available yet.")
else:
    df_all = pd.concat(frames, ignore_index=True)
    df_all = df_all.dropna(subset=["t_end", "score", "pred"])
    df_all["t_end"] = pd.to_numeric(df_all["t_end"], errors="coerce")
    df_all = df_all.dropna(subset=["t_end"])
    df_all = df_all.sort_values("t_end")

    if not df_all.empty:
        window_seconds = WINDOW_MINUTES * 60
        max_t = df_all["t_end"].max()
        cutoff = max_t - window_seconds
        df_all = df_all[df_all["t_end"] >= cutoff]

        if not df_all.empty:
            df_all["dt"] = pd.to_datetime(df_all["t_end"], unit="s")

            latest = df_all.groupby("model").tail(1)
            global_vote = int(latest["pred"].sum() >= 2)
            state = "DDOS" if global_vote == 1 else "NORMAL"
            state_color = "red" if global_vote == 1 else "green"

            st.markdown(f"### Global status: :{state_color}[{state}]")
            st.write("Latest predictions per model")
            st.dataframe(
                latest[["model", "dt", "score", "pred"]].reset_index(drop=True)
            )

            df_all["dt_str"] = df_all["dt"].dt.strftime("%H:%M:%S")
            df_pivot = df_all.pivot_table(
                index="dt_str", columns="model", values="score"
            )
            st.line_chart(df_pivot)
        else:
            st.write(f"No data in the last {WINDOW_MINUTES} minutes.")
    else:
        st.write("No valid prediction rows to display.")

time.sleep(1)
st.rerun()
