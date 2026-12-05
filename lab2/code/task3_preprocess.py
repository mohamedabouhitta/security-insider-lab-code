"""Task 3: clean the data, min-max scale it and select the 20 best features with SelectKBest."""
import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.feature_selection import SelectKBest, chi2
from sklearn.preprocessing import MinMaxScaler

from common import DARK, DATA_CSV, IMAGES, K_BEST, LIGHT, RESULTS, TEAL, clean, load_raw, rank_features, split


def redundant_groups(X, threshold=0.999):
    corr = X.corr().abs().to_numpy()
    names = list(X.columns)
    groups, seen = [], set()
    for i, name in enumerate(names):
        if name in seen:
            continue
        group = [names[j] for j in range(len(names)) if corr[i, j] >= threshold]
        if len(group) > 1:
            groups.append(group)
            seen.update(group)
    return groups


def cicflowmeter_checks(df):
    """How CICFlowMeter computed some columns, read off the data itself."""
    two = df[(df["Total Fwd Packets"] == 1) & (df["Total Backward Packets"] == 1)]
    a, b = two["Total Length of Fwd Packets"], two["Total Length of Bwd Packets"]
    tcp = df[df["Destination Port"].isin([22, 80, 443])]
    padded = tcp["Fwd Packet Length Min"] == 6
    urg = df[df["URG Flag Count"] == 1]
    return {
        "flows_1fwd_1bwd": len(two),
        "packet_length_mean_is_(2a+b)/3": round(float(np.isclose(two["Packet Length Mean"], (2 * a + b) / 3).mean()), 4),
        "packet_length_mean_is_(a+b)/2": round(float(np.isclose(two["Packet Length Mean"], (a + b) / 2).mean()), 4),
        "average_packet_size_is_(2a+b)/2": round(float(np.isclose(two["Average Packet Size"], (2 * a + b) / 2).mean()), 4),
        "flag_columns_max": int(df[[c for c in df.columns if c.endswith("Flag Count")]].max().max()),
        "fwd_min_6_bytes_by_min_seg_size": tcp.loc[padded, "min_seg_size_forward"].value_counts().to_dict(),
        "urg_flows_by_label": urg["Label"].value_counts().to_dict(),
        "urg_flows_with_ack_and_no_psh": round(float(((urg["ACK Flag Count"] == 1) & (urg["PSH Flag Count"] == 0)).mean()), 4),
        "urg_share_benign": round(float(df.loc[df.Label == "BENIGN", "URG Flag Count"].mean()), 4),
        "urg_share_ddos": round(float(df.loc[df.Label == "DDoS", "URG Flag Count"].mean()), 6),
        "ddos_fwd_packet_length_max": df.loc[df.Label == "DDoS", "Fwd Packet Length Max"].value_counts().head(3).to_dict(),
    }


def plot_scores(scores, top, groups):
    duplicate = {name for group in groups for name in group[1:]}
    names = top[::-1]
    values = [scores[n] / 1000 for n in names]
    colors = [LIGHT if n in duplicate else TEAL for n in names]
    fig, ax = plt.subplots(figsize=(6.4, 4.3))
    ax.barh(names, values, color=colors, edgecolor=[TEAL] * len(names), linewidth=0.6)
    ax.set_xlabel("ANOVA F-score (thousands, training data)")
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.tick_params(colors=DARK, labelsize=8.5)
    fig.tight_layout()
    fig.savefig(IMAGES / "lab2_top20_features.png", dpi=300)
    plt.close(fig)


def main():
    raw = load_raw()
    checks = cicflowmeter_checks(raw)
    df, log = clean(raw)
    log["column_names_with_leading_space"] = sum(c != c.strip() for c in pd.read_csv(DATA_CSV, nrows=0).columns)
    log["cicflowmeter_checks"] = checks
    train_part = split(df)
    big = train_part[0]["Max Packet Length"] > 1500
    log["train_share_with_packet_over_1500"] = {
        name: round(float(big[train_part[2] == label].mean()), 4) for label, name in ((0, "BENIGN"), (1, "DDoS"))
    }
    X_train, X_test, y_train, y_test = split(df)
    log["train_rows"], log["test_rows"] = len(X_train), len(X_test)
    log["train_ddos_share"] = round(float(y_train.mean()), 4)
    log["test_ddos_share"] = round(float(y_test.mean()), 4)

    scaler = MinMaxScaler().fit(X_train)
    examples = ["Flow Duration", "Bwd Packet Length Mean", "Destination Port"]
    log["scaling_examples"] = {
        name: {
            "train_min": float(X_train[name].min()),
            "train_max": float(X_train[name].max()),
            "scaled_test_min": float(scaler.transform(X_test)[:, X_train.columns.get_loc(name)].min()),
            "scaled_test_max": float(scaler.transform(X_test)[:, X_train.columns.get_loc(name)].max()),
        }
        for name in examples
    }
    scaled_test = scaler.transform(X_test)
    log["test_values_outside_0_1"] = int(((scaled_test < 0) | (scaled_test > 1)).sum())

    scores, top = rank_features(X_train, y_train)
    chi = SelectKBest(chi2, k=K_BEST).fit(scaler.transform(X_train), y_train)
    chi_top = set(X_train.columns[chi.get_support()])
    groups = redundant_groups(X_train[top])

    log["features_ranked"] = {name: round(float(s), 1) for name, s in scores.items()}
    log["top20"] = top
    log["top20_chi2_overlap"] = len(chi_top & set(top))
    log["top20_chi2_only"] = sorted(chi_top - set(top))
    log["top20_redundant_groups"] = groups
    log["top20_distinct"] = K_BEST - sum(len(g) - 1 for g in groups)
    log["lowest_scored"] = {name: round(float(s), 2) for name, s in scores.tail(5).items()}

    plot_scores(scores, top, groups)
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "task3_preprocessing.json").write_text(json.dumps(log, indent=2))
    (RESULTS / "top20_features.json").write_text(json.dumps(top, indent=2))

    print(json.dumps({k: v for k, v in log.items() if k != "features_ranked"}, indent=2))
    print("\nTop 20 (F-score):")
    for i, name in enumerate(top, 1):
        print(f"{i:2d}. {name:30s} {scores[name]:12.1f}")


if __name__ == "__main__":
    main()
