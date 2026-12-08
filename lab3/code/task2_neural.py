"""Task 2: neural networks (MLP, LSTM, CNN) in PyTorch on the same 20 features."""
import time

import numpy as np
import torch
from sklearn.model_selection import train_test_split
from torch import nn

from common import IMAGES, RESULTS, SEED, dump, evaluate, prepare, save_scores

EPOCHS, PATIENCE, BATCH, LR, CLIP = 60, 8, 512, 1e-3, 1.0


class MLP(nn.Module):
    def __init__(self, n):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(n, 64), nn.ReLU(), nn.Linear(64, 32), nn.ReLU(), nn.Linear(32, 1))

    def forward(self, x):  # x: (batch, features)
        return self.net(x).squeeze(1)


class LSTM(nn.Module):
    """The 20 features are read one after another as a sequence of length 20 with one value per step."""

    def __init__(self, n):
        super().__init__()
        self.lstm = nn.LSTM(input_size=1, hidden_size=32, batch_first=True)
        self.out = nn.Linear(32, 1)

    def forward(self, x):
        _, (h, _) = self.lstm(x.unsqueeze(-1))  # (batch, 20, 1)
        return self.out(h[-1]).squeeze(1)


class CNN(nn.Module):
    """1D convolutions over the 20 features, treated as a signal with one channel."""

    def __init__(self, n):
        super().__init__()
        self.conv = nn.Sequential(
            nn.Conv1d(1, 16, 3, padding=1), nn.ReLU(),
            nn.Conv1d(16, 32, 3, padding=1), nn.ReLU(),
            nn.MaxPool1d(2),
        )
        self.head = nn.Sequential(nn.Flatten(), nn.Linear(32 * (n // 2), 32), nn.ReLU(), nn.Linear(32, 1))

    def forward(self, x):
        return self.head(self.conv(x.unsqueeze(1))).squeeze(1)


def batches(X, y, shuffle, gen):
    idx = torch.randperm(len(X), generator=gen) if shuffle else torch.arange(len(X))
    for i in range(0, len(X), BATCH):
        j = idx[i:i + BATCH]
        yield X[j], y[j]


def predict(model, X):
    model.eval()
    out = []
    with torch.no_grad():
        for i in range(0, len(X), 4096):
            out.append(torch.sigmoid(model(X[i:i + 4096])))
    return torch.cat(out).numpy()


def train(model, X_tr, y_tr, X_val, y_val):
    gen = torch.Generator().manual_seed(SEED)
    opt = torch.optim.Adam(model.parameters(), lr=LR)
    sched = torch.optim.lr_scheduler.ReduceLROnPlateau(opt, factor=0.5, patience=3)
    loss_fn = nn.BCEWithLogitsLoss()
    best, best_state, wait, history = float("inf"), None, 0, []
    for epoch in range(1, EPOCHS + 1):
        model.train()
        total = 0.0
        for xb, yb in batches(X_tr, y_tr, True, gen):
            opt.zero_grad()
            loss = loss_fn(model(xb), yb)
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), CLIP)
            opt.step()
            total += loss.item() * len(xb)
        model.eval()
        with torch.no_grad():
            val_loss = loss_fn(model(X_val), y_val).item()
        sched.step(val_loss)
        history.append({"epoch": epoch, "train_loss": total / len(X_tr), "val_loss": val_loss})
        print(f"  epoch {epoch:2d} train {total / len(X_tr):.4f} val {val_loss:.4f}", flush=True)
        if val_loss < best - 1e-5:
            best, best_state, wait = val_loss, {k: v.clone() for k, v in model.state_dict().items()}, 0
        else:
            wait += 1
            if wait >= PATIENCE:
                break
    model.load_state_dict(best_state)
    return history


def main():
    torch.manual_seed(SEED)
    np.random.seed(SEED)
    torch.set_num_threads(4)
    X_train, X_test, y_train, y_test, _ = prepare()
    X_tr, X_val, y_tr, y_val = train_test_split(X_train, y_train, test_size=0.1, stratify=y_train, random_state=SEED)
    t = lambda a: torch.tensor(a, dtype=torch.float32)
    X_tr, X_val, Xt, y_tr, y_val = t(X_tr), t(X_val), t(X_test), t(y_tr), t(y_val)
    n = X_tr.shape[1]
    print("train", tuple(X_tr.shape), "validation", tuple(X_val.shape), "test", tuple(Xt.shape))

    rows, curves = [], {}
    for key, name, cls in [("mlp", "MLP", MLP), ("lstm", "LSTM", LSTM), ("cnn", "CNN", CNN)]:
        torch.manual_seed(SEED)
        model = cls(n)
        params = sum(p.numel() for p in model.parameters())
        print(f"{name}: {params} parameters", flush=True)
        start = time.perf_counter()
        history = train(model, X_tr, y_tr, X_val, y_val)
        t_fit = time.perf_counter() - start
        start = time.perf_counter()
        score = predict(model, Xt)
        t_pred = time.perf_counter() - start
        res = evaluate(name, y_test, score, t_fit, t_pred, 0.5,
                       {"parameters": params, "epochs_run": len(history),
                        "best_epoch": int(np.argmin([h["val_loss"] for h in history]) + 1)})
        save_scores(key, score)
        rows.append(res)
        curves[key] = history
        print(f"{name:6s} acc={res['accuracy']:.4f} prec={res['precision']:.4f} rec={res['recall']:.4f} "
              f"f1={res['f1']:.4f} auc={res['roc_auc']:.4f} fit={t_fit:.1f}s", flush=True)
        dump(RESULTS / "task2_metrics.json", rows)
        dump(RESULTS / "task2_curves.json", curves)
    dump(RESULTS / "task2_keys.json", ["mlp", "lstm", "cnn"])


if __name__ == "__main__":
    main()
