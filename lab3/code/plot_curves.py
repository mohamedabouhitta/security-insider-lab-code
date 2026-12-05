"""Validation-loss curves of the three neural networks (figure for the report)."""
import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from common import IMAGES, RESULTS

curves = json.loads((RESULTS / "task2_curves.json").read_text())
fig, ax = plt.subplots(figsize=(6.4, 3.6))
for key, name, color in (("mlp", "MLP", "#1D7C86"), ("lstm", "LSTM", "#F2A33A"), ("cnn", "CNN", "#10272B")):
    ax.plot([h["epoch"] for h in curves[key]], [h["val_loss"] for h in curves[key]], label=name, color=color, lw=1.6)
ax.set_xlabel("Epoch")
ax.set_ylabel("Validation loss")
ax.set_yscale("log")
ax.grid(alpha=0.25)
ax.legend(frameon=False)
for side in ("top", "right"):
    ax.spines[side].set_visible(False)
fig.tight_layout()
fig.savefig(IMAGES / "lab3_nn_curves.png", dpi=250)
