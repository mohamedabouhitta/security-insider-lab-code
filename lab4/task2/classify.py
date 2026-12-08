"""Classifier stage of the real-time cycle: flows from the flowmeter (CSV) -> one verdict per flow."""
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

MODEL = Path(__file__).resolve().parent / "model" / "gb_model.joblib"

# feature name in the dataset (what the model was trained on) -> column name in the CSV of our CICFlowMeter build
RENAME = {
    "Destination Port": "Dst Port",
    "Total Length of Fwd Packets": "Total Length of Fwd Packet",
    "Min Packet Length": "Packet Length Min",
    "Max Packet Length": "Packet Length Max",
    "Avg Fwd Segment Size": "Fwd Segment Size Avg",
    "Avg Bwd Segment Size": "Bwd Segment Size Avg",
    "min_seg_size_forward": "Fwd Seg Size Min",
}


def load_model():
    return joblib.load(MODEL)


def classify(csv_path, bundle, threshold=0.5):
    """Returns the flows with the columns src, dst, dport, proto, p_attack and verdict."""
    flows = pd.read_csv(csv_path)
    flows.columns = [c.strip() for c in flows.columns]
    if flows.empty:
        return flows.assign(p_attack=[], verdict=[])
    cols = [RENAME.get(f, f) for f in bundle["features"]]
    X = flows[cols].replace([np.inf, -np.inf], np.nan).fillna(0).to_numpy(dtype=float)
    span = np.where(bundle["data_max"] > bundle["data_min"], bundle["data_max"] - bundle["data_min"], 1.0)
    X = (X - bundle["data_min"]) / span  # the same min-max scaling as in training
    p = bundle["model"].predict_proba(X)[:, 1]
    return pd.DataFrame({
        "time": flows["Timestamp"], "src": flows["Src IP"], "sport": flows["Src Port"], "dst": flows["Dst IP"], "dport": flows["Dst Port"],
        "proto": flows["Protocol"], "p_attack": p.round(4),
        "verdict": np.where(p >= threshold, "attack", "normal"),
    })
