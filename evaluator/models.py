import os
import numpy as np
import joblib
from keras.models import load_model


def _vector_from_record(record, features):
    vals = [[record.get(f, 0.0) for f in features]]
    x = np.array(vals, dtype=float)
    x = np.nan_to_num(x, nan=0.0, posinf=0.0, neginf=0.0)
    return x


def _matrix_from_window(window, features, seq_len):
    if len(window) < seq_len:
        return None
    seq = window[-seq_len:]
    m = np.array([[r.get(f, 0.0) for f in features] for r in seq], dtype=float)
    m = np.nan_to_num(m, nan=0.0, posinf=0.0, neginf=0.0)
    return m, seq[-1]


def load_model_adapter(model_type, models_dir):
    threshold = 0.5
    if model_type == "rf":
        meta = joblib.load(os.path.join(models_dir, "rf_meta.joblib"))
        features = meta["features"]
        model = joblib.load(os.path.join(models_dir, "rf_model.joblib"))

        def predict(msg):
            kind = msg.get("type")
            if kind == "record":
                rec = msg.get("data", {})
            elif kind == "window":
                window = msg.get("data", [])
                if not window:
                    return None
                rec = window[-1]
            else:
                return None
            x = _vector_from_record(rec, features)
            proba = float(model.predict_proba(x)[0, 1])
            pred = int(proba >= threshold)
            t_end = rec.get("t_end")
            return t_end, proba, pred

        return predict

    if model_type == "lr":
        meta = joblib.load(os.path.join(models_dir, "lr_meta.joblib"))
        features = meta["features"]
        model = joblib.load(os.path.join(models_dir, "lr_model.joblib"))
        scaler = joblib.load(os.path.join(models_dir, "lr_scaler.joblib"))

        def predict(msg):
            kind = msg.get("type")
            if kind == "record":
                rec = msg.get("data", {})
            elif kind == "window":
                window = msg.get("data", [])
                if not window:
                    return None
                rec = window[-1]
            else:
                return None
            x = _vector_from_record(rec, features)
            x_s = scaler.transform(x)
            proba = float(model.predict_proba(x_s)[0, 1])
            pred = int(proba >= threshold)
            t_end = rec.get("t_end")
            return t_end, proba, pred

        return predict

    if model_type == "xgb":
        meta = joblib.load(os.path.join(models_dir, "xgb_meta.joblib"))
        features = meta["features"]
        model = joblib.load(os.path.join(models_dir, "xgb_model.joblib"))

        def predict(msg):
            kind = msg.get("type")
            if kind == "record":
                rec = msg.get("data", {})
            elif kind == "window":
                window = msg.get("data", [])
                if not window:
                    return None
                rec = window[-1]
            else:
                return None
            x = _vector_from_record(rec, features)
            proba = float(model.predict_proba(x)[0, 1])
            pred = int(proba >= threshold)
            t_end = rec.get("t_end")
            return t_end, proba, pred

        return predict

    if model_type == "lstm":
        meta = joblib.load(os.path.join(models_dir, "lstm_meta.joblib"))
        features = meta["features"]
        seq_len = meta["seq_len"]
        model = load_model(os.path.join(models_dir, "lstm_model.keras"))
        scaler = joblib.load(os.path.join(models_dir, "lstm_scaler.joblib"))

        def predict(msg):
            kind = msg.get("type")
            if kind == "window":
                window = msg.get("data", [])
                if not window:
                    return None
                res = _matrix_from_window(window, features, seq_len)
                if res is None:
                    return None
                m, last = res
            elif kind == "record":
                return None
            else:
                return None
            m_s = scaler.transform(m)
            m_s = m_s.reshape(1, seq_len, -1)
            proba = float(model.predict(m_s, verbose=0)[0, 0])
            pred = int(proba >= threshold)
            t_end = last.get("t_end")
            return t_end, proba, pred

        return predict

    raise ValueError(f"unsupported model_type {model_type!r}")
