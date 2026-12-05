"""Shared data preparation for Lab 3.

Same cleaning, split and feature selection as in Lab 2 (code/common.py), so that every
model is trained and tested on exactly the same flows.
"""
import json
import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.feature_selection import SelectKBest, f_classif
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import MinMaxScaler

CODE = Path(__file__).resolve().parent
ROOT = CODE.parent
DATA_CSV = Path(os.environ.get("DDOS_CSV", CODE / "data" / "Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv"))
RESULTS = ROOT / "results"
IMAGES = ROOT / "images"
PREPARED = RESULTS / "prepared.npz"

SEED = 42
K_BEST = 20


def load_and_clean():
    df = pd.read_csv(DATA_CSV)
    df.columns = [c.strip() for c in df.columns]
    df = df.drop(columns=["Fwd Header Length.1"])  # second copy of Fwd Header Length
    feats = df.columns.drop("Label")
    df[feats] = df[feats].replace([np.inf, -np.inf], np.nan)
    df = df[~df[feats].isna().any(axis=1)]
    df = df[~df.duplicated()]
    constant = [c for c in feats if df[c].nunique() == 1]
    return df.drop(columns=constant)


def prepare():
    """Clean, split 80/20, min-max scale and keep the 20 best features (all fitted on the training part)."""
    if PREPARED.exists():
        d = np.load(PREPARED, allow_pickle=True)
        return d["X_train"], d["X_test"], d["y_train"], d["y_test"], list(d["features"])
    df = load_and_clean()
    X = df.drop(columns="Label")
    y = (df["Label"] == "DDoS").astype(int).to_numpy()
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, stratify=y, random_state=SEED)
    scaler = MinMaxScaler().fit(X_train)
    selector = SelectKBest(f_classif, k=K_BEST).fit(scaler.transform(X_train), y_train)
    keep = selector.get_support()
    features = list(X.columns[keep])
    X_train_s = scaler.transform(X_train)[:, keep].astype(np.float32)
    X_test_s = scaler.transform(X_test)[:, keep].astype(np.float32)
    RESULTS.mkdir(exist_ok=True)
    np.savez(PREPARED, X_train=X_train_s, X_test=X_test_s, y_train=y_train, y_test=y_test, features=np.array(features))
    return X_train_s, X_test_s, y_train, y_test, features


def evaluate(name, y_true, score, train_seconds, predict_seconds, threshold=0.5, extra=None):
    """Metrics on the test set. `score` is a probability (or a decision value with threshold 0)."""
    pred = (score >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, pred).ravel()
    out = {
        "model": name,
        "accuracy": float(accuracy_score(y_true, pred)),
        "precision": float(precision_score(y_true, pred)),
        "recall": float(recall_score(y_true, pred)),
        "f1": float(f1_score(y_true, pred)),
        "roc_auc": float(roc_auc_score(y_true, score)),
        "tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp),
        "train_seconds": round(train_seconds, 2),
        "predict_seconds": round(predict_seconds, 2),
    }
    if extra:
        out.update(extra)
    return out


def save_scores(name, score):
    RESULTS.mkdir(exist_ok=True)
    np.save(RESULTS / f"scores_{name}.npy", np.asarray(score, dtype=np.float32))


def timed(fn, *args, **kwargs):
    start = time.perf_counter()
    result = fn(*args, **kwargs)
    return result, time.perf_counter() - start


def dump(path, obj):
    Path(path).write_text(json.dumps(obj, indent=2))
