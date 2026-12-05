"""Shared loading, cleaning, splitting and feature ranking for the Lab 2 scripts."""
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.feature_selection import SelectKBest, f_classif
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import MinMaxScaler

CODE = Path(__file__).resolve().parent
DATA_CSV = CODE / "data" / "Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv"
MODELS = CODE / "models"
RESULTS = CODE / "results"
IMAGES = CODE.parent / "images"

SEED = 42
K_BEST = 20
CLASSES = ["BENIGN", "DDoS"]

TEAL = "#1D7C86"
ORANGE = "#F2A33A"
LIGHT = "#EAF2F2"
DARK = "#10272B"
GREY = "#8A9A9C"


def load_raw(path=DATA_CSV):
    df = pd.read_csv(path)
    df.columns = [c.strip() for c in df.columns]
    return df


def clean(df):
    """Clean the raw frame; the index keeps the original row number (= time order)."""
    log = {"raw_rows": len(df), "raw_columns": df.shape[1]}

    duplicate_column = "Fwd Header Length.1"
    log["duplicate_column_identical"] = bool((df["Fwd Header Length"] == df[duplicate_column]).all())
    df = df.drop(columns=[duplicate_column])

    feats = df.columns.drop("Label")
    values = df[feats].to_numpy(dtype=float)
    inf_cols = feats[np.isinf(values).any(axis=0)].tolist()
    nan_cols = feats[np.isnan(values).any(axis=0)].tolist()
    log["inf_cells"] = int(np.isinf(values).sum())
    log["nan_cells"] = int(np.isnan(values).sum())
    log["inf_columns"] = inf_cols
    log["nan_columns"] = nan_cols

    df[feats] = df[feats].replace([np.inf, -np.inf], np.nan)
    bad = df[feats].isna().any(axis=1)
    log["inf_nan_rows"] = int(bad.sum())
    log["inf_nan_rows_by_label"] = df.loc[bad, "Label"].value_counts().to_dict()
    log["inf_nan_rows_flow_duration"] = df.loc[bad, "Flow Duration"].value_counts().to_dict()
    df = df[~bad]

    dup = df.duplicated()
    log["duplicate_rows"] = int(dup.sum())
    log["duplicate_rows_by_label"] = df.loc[dup, "Label"].value_counts().to_dict()
    df = df[~dup]

    constant = [c for c in feats if df[c].nunique() == 1]
    log["constant_columns"] = constant
    df = df.drop(columns=constant)

    log["clean_rows"] = len(df)
    log["clean_features"] = df.shape[1] - 1
    log["clean_labels"] = df["Label"].value_counts().to_dict()
    return df, log


def split(df):
    X = df.drop(columns="Label")
    y = (df["Label"] == "DDoS").astype(int)
    return train_test_split(X, y, test_size=0.2, stratify=y, random_state=SEED)


def rank_features(X_train, y_train):
    """ANOVA F-scores of all features, computed on the min-max scaled training data only."""
    scaled = MinMaxScaler().fit_transform(X_train)
    selector = SelectKBest(f_classif, k=K_BEST).fit(scaled, y_train)
    scores = pd.Series(selector.scores_, index=X_train.columns)
    chosen = X_train.columns[selector.get_support()]
    return scores.sort_values(ascending=False), list(scores[chosen].sort_values(ascending=False).index)


def top_features(X_train, y_train, exclude=()):
    scores, _ = rank_features(X_train.drop(columns=list(exclude)), y_train)
    return list(scores.head(K_BEST).index)
