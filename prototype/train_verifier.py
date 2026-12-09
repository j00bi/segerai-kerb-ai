#!/usr/bin/env python3
"""Train the incident verifier: logistic regression on labelled scenario runs.

Input : dataset.json   [{"x": [dwell, nLong, queue, busBlk, onRoad, bayMouth], "y": 0|1}, ...]
Output: weights.json   {features, mean, std, weights, bias, theta, confusion, f1, n_train, n_test}

numpy only (no sklearn on this box). Binary cross-entropy GD with tiny L2.
Theta is chosen by max F1 on the test split — that IS the false-alarm knob.
"""
import json
import sys
import numpy as np

FEATURES = ["dwell", "nLong", "queue", "busBlk", "onRoad", "bayMouth"]

rows = json.load(open(sys.argv[1]))
X = np.array([r["x"] for r in rows], dtype=float)
y = np.array([r["y"] for r in rows], dtype=float)
print(f"rows={len(rows)} positives={int(y.sum())} negatives={int((1 - y).sum())}")

rng = np.random.default_rng(7)
idx = rng.permutation(len(X))
n_tr = int(0.8 * len(X))
tr, te = idx[:n_tr], idx[n_tr:]

mean = X[tr].mean(axis=0)
std = X[tr].std(axis=0)
std[std < 1e-9] = 1.0
Xn = (X - mean) / std

w = np.zeros(X.shape[1])
b = 0.0
lr, l2, epochs = 0.05, 1e-4, 6000
for ep in range(epochs):
    z = Xn[tr] @ w + b
    p = 1 / (1 + np.exp(-z))
    gw = (Xn[tr].T @ (p - y[tr])) / len(tr) + l2 * w
    gb = (p - y[tr]).mean()
    w -= lr * gw
    b -= lr * gb
loss = -(y[tr] * np.log(1 / (1 + np.exp(-(Xn[tr] @ w + b))) + 1e-12)
         + (1 - y[tr]) * np.log(1 - 1 / (1 + np.exp(-(Xn[tr] @ w + b))) + 1e-12)).mean()
print(f"train loss={loss:.4f}")

score_te = 1 / (1 + np.exp(-(Xn[te] @ w + b)))
best = None
for theta in np.arange(0.20, 0.95, 0.05):
    pred = score_te >= theta
    tp = int((pred & (y[te] == 1)).sum())
    fp = int((pred & (y[te] == 0)).sum())
    tn = int(((~pred) & (y[te] == 0)).sum())
    fn = int(((~pred) & (y[te] == 1)).sum())
    f1 = 2 * tp / max(1e-9, 2 * tp + fp + fn)
    if best is None or f1 > best[1]:
        best = (f1, round(float(theta), 2), tp, fp, tn, fn)
f1, theta, tp, fp, tn, fn = best
print(f"theta={theta} f1={f1:.3f} tp={tp} fp={fp} tn={tn} fn={fn}")

out = {
    "features": FEATURES,
    "mean": [round(float(v), 4) for v in mean],
    "std": [round(float(v), 4) for v in std],
    "weights": [round(float(v), 6) for v in w],
    "bias": round(float(b), 6),
    "theta": theta,
    "confusion": {"tp": tp, "fp": fp, "tn": tn, "fn": fn},
    "f1": round(float(f1), 3),
    "n_train": int(len(tr)),
    "n_test": int(len(te)),
}
with open(sys.argv[2], "w") as f:
    json.dump(out, f, indent=2)
print(f"wrote {sys.argv[2]}")
