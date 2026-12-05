"""Lab 4, Task 2: train the Gradient Boosting classifier of Lab 3 once and save it for the real-time cycle.

Same cleaning, split (80/20, seed 42), min-max scaling and ANOVA top-20 features as in Lab 2 and Lab 3,
so the model is the same one that scored 99.94% there. Saves the model together with the 20 feature
names and their min/max values (the scaler), because the live flows must be scaled the same way.
"""
import os
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.feature_selection import SelectKBest, f_classif
from sklearn.metrics import accuracy_score, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import MinMaxScaler

CSV = Path(os.environ.get("DDOS_CSV", "data/Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv"))
OUT = Path(__file__).resolve().parent / "model" / "gb_model.joblib"
SEED, K_BEST = 42, 20

df = pd.read_csv(CSV)
df.columns = [c.strip() for c in df.columns]
df = df.drop(columns=["Fwd Header Length.1"])
feats = df.columns.drop("Label")
df[feats] = df[feats].replace([np.inf, -np.inf], np.nan)
df = df[~df[feats].isna().any(axis=1)]
df = df[~df.duplicated()]
df = df.drop(columns=[c for c in feats if df[c].nunique() == 1])
X, y = df.drop(columns="Label"), (df["Label"] == "DDoS").astype(int).to_numpy()
print("flows", len(df), "features", X.shape[1])

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, stratify=y, random_state=SEED)
scaler = MinMaxScaler().fit(X_train)
keep = SelectKBest(f_classif, k=K_BEST).fit(scaler.transform(X_train), y_train).get_support()
features = list(X.columns[keep])

model = GradientBoostingClassifier(random_state=SEED).fit(scaler.transform(X_train)[:, keep], y_train)
pred = model.predict(scaler.transform(X_test)[:, keep])
tn, fp, fn, tp = confusion_matrix(y_test, pred).ravel()
print(f"test accuracy {accuracy_score(y_test, pred):.4f}  false alarms {fp}  missed attacks {fn}")

OUT.parent.mkdir(exist_ok=True)
joblib.dump({"model": model, "features": features,
             "data_min": scaler.data_min_[keep], "data_max": scaler.data_max_[keep]}, OUT)
print("saved", OUT, f"{OUT.stat().st_size / 1e6:.1f} MB")
print(features)
