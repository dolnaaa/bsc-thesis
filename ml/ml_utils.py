import os
import numpy as np
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (
    accuracy_score,
    precision_recall_fscore_support,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
import joblib

FEATURE_COLUMNS = [
    "pkts",
    "bytes",
    "pps",
    "bps",
    "avg_pkt_size",
    "tcp_pkts",
    "udp_pkts",
    "icmp_pkts",
    "other_l4_pkts",
    "tcp_ratio",
    "udp_ratio",
    "icmp_ratio",
    "syn_pkts",
    "ack_pkts",
    "fin_pkts",
    "rst_pkts",
    "syn_fin_ratio",
    "icmp_echo_req",
    "icmp_unreach",
    "active_flows",
    "active_src_ips",
    "active_dst_ips",
    "unique_dst_ports",
    "avg_pkts_per_flow",
    "avg_bytes_per_flow",
    "avg_flow_duration",
    "syn_per_flow",
    "ack_per_flow",
    "distinct_ip_pairs",
]


def clean_dataframe(df, target_col="label"):
    df = df.copy()
    df = df.replace([np.inf, -np.inf], np.nan)
    if target_col in df.columns:
        df = df.dropna(subset=[target_col])
    numeric_cols = df.select_dtypes(include=[np.number]).columns
    for col in numeric_cols:
        if col == target_col:
            continue
        df[col] = df[col].fillna(0.0)
    return df


def split_train_val_test(df, time_col, target_col, train_frac=0.6, val_frac=0.2):
    df = df.sort_values(time_col).reset_index(drop=True)
    n = len(df)
    train_end = int(n * train_frac)
    val_end = train_end + int(n * val_frac)
    df_train = df.iloc[:train_end]
    df_val = df.iloc[train_end:val_end]
    df_test = df.iloc[val_end:]
    return df_train, df_val, df_test


def split_train_val_test_stratified(
    df, target_col, train_frac=0.6, val_frac=0.2, random_state=42
):
    df = df.reset_index(drop=True)
    y = df[target_col].values
    df_train, df_temp = train_test_split(
        df,
        train_size=train_frac,
        stratify=y,
        shuffle=True,
        random_state=random_state,
    )
    y_temp = df_temp[target_col].values
    val_size = val_frac / (1.0 - train_frac)
    df_val, df_test = train_test_split(
        df_temp,
        train_size=val_size,
        stratify=y_temp,
        shuffle=True,
        random_state=random_state,
    )
    return (
        df_train.reset_index(drop=True),
        df_val.reset_index(drop=True),
        df_test.reset_index(drop=True),
    )


def get_X_y(df, feature_cols, target_col):
    X = df[feature_cols].values
    y = df[target_col].values
    return X, y


def make_scaled_features(X_train, X_val, X_test):
    scaler = StandardScaler()
    scaler.fit(X_train)
    X_train_s = scaler.transform(X_train)
    X_val_s = scaler.transform(X_val)
    X_test_s = scaler.transform(X_test)
    return X_train_s, X_val_s, X_test_s, scaler


def evaluate_classifier(y_true, y_pred, y_proba=None):
    acc = accuracy_score(y_true, y_pred)
    prec, rec, f1, _ = precision_recall_fscore_support(y_true, y_pred, average="binary")
    print("accuracy", acc)
    print("precision", prec)
    print("recall", rec)
    print("f1", f1)
    if y_proba is not None:
        try:
            auc = roc_auc_score(y_true, y_proba)
            print("roc_auc", auc)
        except Exception:
            pass


def make_lstm_sequences_from_arrays(X, y, seq_len):
    X = np.asarray(X)
    y = np.asarray(y)
    n = X.shape[0]
    xs = []
    ys = []
    for i in range(n - seq_len + 1):
        xs.append(X[i : i + seq_len])
        ys.append(y[i + seq_len - 1])
    return np.array(xs), np.array(ys)


def save_sklearn_model(model, path):
    d = os.path.dirname(path)
    if d and not os.path.exists(d):
        os.makedirs(d)
    joblib.dump(model, path)


def save_scaler(scaler, path):
    d = os.path.dirname(path)
    if d and not os.path.exists(d):
        os.makedirs(d)
    joblib.dump(scaler, path)


def save_lstm_model(model, path):
    d = os.path.dirname(path)
    if d and not os.path.exists(d):
        os.makedirs(d)
    model.save(path)
