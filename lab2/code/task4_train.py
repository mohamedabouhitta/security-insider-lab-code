"""Task 4: train Logistic Regression and a Decision Tree on the 20 selected features and evaluate them."""
import json
import time

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import sklearn
from matplotlib.colors import LinearSegmentedColormap
from sklearn.base import clone
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import GridSearchCV, StratifiedKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import MinMaxScaler
from sklearn.tree import DecisionTreeClassifier

from common import (
    CLASSES,
    DARK,
    IMAGES,
    MODELS,
    RESULTS,
    SEED,
    TEAL,
    clean,
    load_raw,
    split,
    top_features,
)

SEARCH = {
    "Logistic Regression": (
        LogisticRegression(max_iter=5000),
        {"logisticregression__C": [0.1, 1, 10, 100]},
    ),
    "Decision Tree": (
        DecisionTreeClassifier(random_state=SEED),
        {"decisiontreeclassifier__max_depth": [3, 5, 10, None]},
    ),
}
FILES = {"Logistic Regression": "logistic_regression.joblib", "Decision Tree": "decision_tree.joblib"}


def scores(y_true, pred, proba=None):
    tn, fp, fn, tp = confusion_matrix(y_true, pred, labels=[0, 1]).ravel()
    out = {
        "accuracy": accuracy_score(y_true, pred),
        "precision": precision_score(y_true, pred, zero_division=0),
        "recall": recall_score(y_true, pred),
        "f1": f1_score(y_true, pred),
        "false_positive_rate": fp / (fp + tn),
        "tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp),
    }
    if proba is not None:
        out["roc_auc"] = roc_auc_score(y_true, proba)
    return {k: (round(v, 5) if isinstance(v, float) else v) for k, v in out.items()}


def evaluate(model, X, y):
    start = time.perf_counter()
    pred = model.predict(X)
    seconds = time.perf_counter() - start
    result = scores(y, pred, model.predict_proba(X)[:, 1])
    result["predict_seconds"] = round(seconds, 4)
    result["predict_us_per_flow_batch"] = round(seconds / len(X) * 1e6, 3)
    return result


def tree_rules(pipe, features, depth=2):
    """Top split rules of the tree with thresholds converted back to raw feature units."""
    scaler, tree = pipe.named_steps["minmaxscaler"], pipe.named_steps["decisiontreeclassifier"].tree_
    rules = []

    def walk(node, level, path):
        if level == depth or tree.children_left[node] == -1:
            counts = tree.value[node][0] * tree.weighted_n_node_samples[node]
            rules.append({
                "path": path,
                "samples": int(tree.n_node_samples[node]),
                "benign": int(round(counts[0])),
                "ddos": int(round(counts[1])),
            })
            return
        f = tree.feature[node]
        raw = tree.threshold[node] * scaler.data_range_[f] + scaler.data_min_[f]
        name = features[f]
        walk(tree.children_left[node], level + 1, path + [f"{name} <= {raw:.1f}"])
        walk(tree.children_right[node], level + 1, path + [f"{name} > {raw:.1f}"])

    walk(0, 0, [])
    return rules


def plot_confusion(results):
    cmap = LinearSegmentedColormap.from_list("teal", ["#FFFFFF", TEAL])
    fig, axes = plt.subplots(1, 2, figsize=(6.4, 2.8))
    for ax, (name, res) in zip(axes, results.items()):
        cm = np.array([[res["tn"], res["fp"]], [res["fn"], res["tp"]]])
        ax.imshow(cm / cm.sum(axis=1, keepdims=True), cmap=cmap, vmin=0, vmax=1)
        for (i, j), v in np.ndenumerate(cm):
            share = v / cm[i].sum()
            ax.text(j, i, f"{v:,}", ha="center", va="center", fontsize=11,
                    color="white" if share > 0.5 else DARK, fontweight="bold")
        ax.set_xticks([0, 1], [f"pred. {c}" for c in CLASSES], fontsize=8.5)
        ax.set_yticks([0, 1], [f"true {c}" for c in CLASSES], fontsize=8.5)
        ax.set_title(name, fontsize=10, color=DARK)
        for side in ax.spines.values():
            side.set_visible(False)
    fig.tight_layout()
    fig.savefig(IMAGES / "lab2_confusion_matrices.png", dpi=300)
    plt.close(fig)


def fit_with(params_from, X_train, y_train):
    model = clone(params_from)
    start = time.perf_counter()
    model.fit(X_train, y_train)
    return model, time.perf_counter() - start


def main():
    df, _ = clean(load_raw())
    X_train, X_test, y_train, y_test = split(df)
    features = json.loads((RESULTS / "top20_features.json").read_text())
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)

    out = {"sklearn": sklearn.__version__, "features": features, "models": {}}
    best = {}
    for name, (clf, grid) in SEARCH.items():
        search = GridSearchCV(make_pipeline(MinMaxScaler(), clf), grid, scoring="f1", cv=cv, n_jobs=-1)
        search.fit(X_train[features], y_train)
        model, fit_seconds = fit_with(search.best_estimator_, X_train[features], y_train)
        best[name] = model
        cv_table = [
            {"params": {k.split("__")[1]: v for k, v in p.items()},
             "f1_mean": round(m, 5), "f1_std": round(s, 5)}
            for p, m, s in zip(search.cv_results_["params"],
                               search.cv_results_["mean_test_score"],
                               search.cv_results_["std_test_score"])
        ]
        result = evaluate(model, X_test[features], y_test)
        result["fit_seconds"] = round(fit_seconds, 3)
        out["models"][name] = {
            "best_params": {k.split("__")[1]: v for k, v in search.best_params_.items()},
            "cv": cv_table,
            "test": result,
        }
        MODELS.mkdir(exist_ok=True)
        joblib.dump({"model": model, "features": features}, MODELS / FILES[name])

    lr = best["Logistic Regression"].named_steps["logisticregression"]
    out["logreg_coefficients"] = dict(sorted(
        ((f, round(float(c), 3)) for f, c in zip(features, lr.coef_[0])), key=lambda kv: -abs(kv[1])))
    dt_pipe = best["Decision Tree"]
    dt = dt_pipe.named_steps["decisiontreeclassifier"]
    out["tree"] = {
        "depth": int(dt.get_depth()),
        "leaves": int(dt.get_n_leaves()),
        "importances": dict(sorted(
            ((f, round(float(v), 4)) for f, v in zip(features, dt.feature_importances_) if v > 0),
            key=lambda kv: -kv[1])),
        "rules_depth2": tree_rules(dt_pipe, features),
    }

    port_rule = (X_test["Destination Port"] == 80).astype(int)
    out["baseline_port80_rule"] = scores(y_test, port_rule)

    no_port = top_features(X_train, y_train, exclude=["Destination Port"])
    out["without_port"] = {"features": no_port, "models": {}}
    for name, model in best.items():
        m, _ = fit_with(model, X_train[no_port], y_train)
        out["without_port"]["models"][name] = evaluate(m, X_test[no_port], y_test)

    ordered = df.sort_index()
    cut = int(len(ordered) * 0.7)
    early, late = ordered.iloc[:cut], ordered.iloc[cut:]
    Xe, ye = early.drop(columns="Label"), (early["Label"] == "DDoS").astype(int)
    Xl, yl = late.drop(columns="Label"), (late["Label"] == "DDoS").astype(int)
    time_features = top_features(Xe, ye)
    out["time_split"] = {
        "train_rows": len(early), "test_rows": len(late),
        "test_ddos_share": round(float(yl.mean()), 4),
        "same_features": len(set(time_features) & set(features)),
        "models": {},
    }
    for name, model in best.items():
        m, _ = fit_with(model, Xe[time_features], ye)
        out["time_split"]["models"][name] = evaluate(m, Xl[time_features], yl)

    plot_confusion({name: out["models"][name]["test"] for name in SEARCH})
    (RESULTS / "task4_metrics.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
