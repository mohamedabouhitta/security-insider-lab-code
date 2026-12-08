"""Task 3: comparison table (accuracy, precision, recall, F1) and ROC curves of all models."""
import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from sklearn.metrics import roc_curve

from common import IMAGES, PREPARED, RESULTS

KEYS = {
    "Gaussian Naive Bayes": "gaussian_nb", "Gradient Boosting": "gradient_boosting", "AdaBoost": "adaboost",
    "k-Nearest Neighbors": "knn", "SVM (RBF kernel)": "svm", "MLP": "mlp", "LSTM": "lstm", "CNN": "cnn",
}
COLORS = ["#8A9A9C", "#F2A33A", "#C8553D", "#5B7C99", "#8E7DBE", "#1D7C86", "#2E8B57", "#10272B"]
pct = lambda v: f"{100 * v:.2f}"


def main():
    rows = json.loads((RESULTS / "task1_metrics.json").read_text()) + json.loads((RESULTS / "task2_metrics.json").read_text())
    y_test = np.load(PREPARED, allow_pickle=True)["y_test"]

    with open(RESULTS / "comparison_table.csv", "w") as f:
        f.write("model,accuracy,precision,recall,f1,roc_auc,false_alarms,missed_attacks,train_seconds,predict_seconds\n")
        for r in rows:
            f.write(f"{r['model']},{pct(r['accuracy'])},{pct(r['precision'])},{pct(r['recall'])},{pct(r['f1'])},"
                    f"{r['roc_auc']:.4f},{r['fp']},{r['fn']},{r['train_seconds']},{r['predict_seconds']}\n")

    lines = []
    for r in rows:
        lines.append(f"{r['model']} & {pct(r['accuracy'])} & {pct(r['precision'])} & {pct(r['recall'])} & {pct(r['f1'])} "
                     f"& {r['roc_auc']:.4f} \\\\")
    (RESULTS / "comparison_table.tex").write_text("\n".join(lines) + "\n")
    lines = []
    for r in rows:
        lines.append(f"{r['model']} & {r['fp']:,} & {r['fn']:,} & {r['train_seconds']:.1f} & {r['predict_seconds']:.2f} \\\\".replace(",", "\\,"))
    (RESULTS / "comparison_errors.tex").write_text("\n".join(lines) + "\n")

    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.6))
    for ax, zoom in zip(axes, (False, True)):
        for r, color in zip(rows, COLORS):
            score = np.load(RESULTS / f"scores_{KEYS[r['model']]}.npy")
            fpr, tpr, _ = roc_curve(y_test, score)
            ax.plot(fpr, tpr, color=color, lw=1.6, label=r['model'])
        if not zoom:
            ax.plot([0, 1], [0, 1], color="#bbbbbb", lw=1, ls="--")
            ax.set_title("ROC curves, all models")
        else:
            ax.set_xlim(0, 0.1)
            ax.set_ylim(0.9, 1.0005)
            ax.set_title("Zoom: false positive rate up to 0.1")
        ax.set_xlabel("False positive rate")
        ax.set_ylabel("True positive rate")
        ax.grid(alpha=0.25)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
    axes[0].legend(loc="lower right", fontsize=7.5, frameon=False)
    fig.tight_layout()
    fig.savefig(IMAGES / "lab3_roc.png", dpi=250)
    plt.close(fig)

    print(f"{'model':24s} {'acc':>7s} {'prec':>7s} {'rec':>7s} {'f1':>7s} {'auc':>7s}")
    for r in rows:
        print(f"{r['model']:24s} {pct(r['accuracy']):>7s} {pct(r['precision']):>7s} {pct(r['recall']):>7s} {pct(r['f1']):>7s} {r['roc_auc']:.4f}")


if __name__ == "__main__":
    main()
