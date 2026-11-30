"""Train the website classifier: which site was opened during a 10 s trace?

Usage (from the project folder):
    python windows/train.py                      # data_windows/ (Windows data)
    python windows/train.py --data data          # any other data folder, e.g. the Mac data

What it does:
  1. loads every 10 s trial (label = site, 'idle' = nothing opened)
  2. per site, holds out the LAST 20% of trials (by time) as the test set,
     so the test is "trials recorded after the ones the model learned from"
  3. turns each trial into 500 features (windows/frost_features.py)
  4. trains HistGradientBoosting + ExtraTrees, averaged (soft voting)
  5. prints accuracy per site, saves windows/out/confusion.png
  6. retrains on ALL trials and saves windows/out/model.joblib for predict.py
"""

import argparse
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from frost_features import BLOCKS, N_BINS, features, load_trials, shifted  # noqa: E402

try:
    import joblib
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from sklearn.ensemble import ExtraTreesClassifier, HistGradientBoostingClassifier, VotingClassifier
    from sklearn.metrics import accuracy_score, confusion_matrix
except ImportError:
    print("Missing packages. Run: python -m pip install numpy scikit-learn matplotlib joblib")
    sys.exit(1)

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(__file__).resolve().parent / "out"
SEED = 0
# Training copies moved in time: the site opens at 2 s +- these. Real page
# loads never start exactly on cue, so this makes the model less picky.
SHIFTS_S = (-0.2, -0.1, 0.1, 0.2)


def make_model():
    hgb = HistGradientBoostingClassifier(max_iter=300, learning_rate=0.05, max_leaf_nodes=15,
                                         l2_regularization=1.0, random_state=SEED)
    et = ExtraTreesClassifier(n_estimators=500, max_features=0.5, random_state=SEED, n_jobs=-1)
    return VotingClassifier([("hgb", hgb), ("et", et)], voting="soft")


def build(trials, augment):
    X, y = [], []
    for t in trials:
        X.append(features(t["trace"], t["times"]))
        y.append(t["site"])
        if augment:
            for s in SHIFTS_S:
                X.append(features(*shifted(t["trace"], t["times"], s)))
                y.append(t["site"])
    return np.stack(X), np.array(y, dtype=object)


def split(trials, test_frac):
    """Per site: oldest (1 - test_frac) for training, newest test_frac for testing."""
    train, test = [], []
    for site in sorted({t["site"] for t in trials}):
        recs = sorted((t for t in trials if t["site"] == site), key=lambda t: t["ts"])
        n_test = max(1, int(round(len(recs) * test_frac)))
        train += recs[:-n_test]
        test += recs[-n_test:]
    return train, test


def plot_confusion(true, pred, sites, acc, path):
    cm = confusion_matrix(true, pred, labels=sites)
    cmn = cm / np.maximum(cm.sum(1, keepdims=True), 1)
    fig, ax = plt.subplots(figsize=(1 + 0.75 * len(sites), 0.8 + 0.7 * len(sites)))
    ax.imshow(cmn, cmap="Blues", vmin=0, vmax=1)
    for i in range(len(sites)):
        for j in range(len(sites)):
            if cm[i, j]:
                ax.text(j, i, cm[i, j], ha="center", va="center", fontsize=9,
                        color="white" if cmn[i, j] > 0.5 else "black")
    ax.set_xticks(range(len(sites)), sites, rotation=45, ha="right")
    ax.set_yticks(range(len(sites)), sites)
    ax.set(xlabel="predicted", ylabel="true", title=f"Test accuracy {acc:.1%}")
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", default="data_windows", help="folder with the .jsonl files")
    ap.add_argument("--test-frac", type=float, default=0.2)
    ap.add_argument("--no-augment", action="store_true", help="skip the time-shifted training copies")
    args = ap.parse_args()

    data_dir = Path(args.data)
    if not data_dir.is_absolute():
        data_dir = ROOT / data_dir
    trials = load_trials(data_dir)
    if not trials:
        print(f"No 10 s trials found in {data_dir}. Collect data first (windows/README_WINDOWS.md).")
        sys.exit(1)

    counts = Counter(t["site"] for t in trials)
    sites = sorted(counts, key=lambda s: (s != "idle", s))
    print(f"{len(trials)} trials from {data_dir}")
    for s in sites:
        print(f"  {s:<12}{counts[s]:>5}")
    if len(sites) < 2:
        print("Need at least two labels (e.g. idle + one site).")
        sys.exit(1)
    if "idle" not in counts:
        print("  note: no 'idle' trials. Add some so the model can tell 'nothing opened'.")

    train, test = split(trials, args.test_frac)
    X_tr, y_tr = build(train, augment=not args.no_augment)
    X_te, y_te = build(test, augment=False)
    print(f"\ntrain {len(train)} trials ({len(X_tr)} rows with shifted copies), test {len(test)} trials")

    model = make_model().fit(X_tr, y_tr)
    pred = model.predict(X_te)
    acc = accuracy_score(y_te, pred)
    chance = 1 / len(sites)

    print(f"\n=== TEST ACCURACY: {acc:.1%}  (random guess: {chance:.1%}) ===")
    for s in sites:
        m = y_te == s
        print(f"  {s:<12}{(pred[m] == s).mean():>7.1%}  ({(pred[m] == s).sum()}/{m.sum()})")

    # Which part of the trace the model relies on (ExtraTrees half)
    imp = model.named_estimators_["et"].feature_importances_.reshape(len(BLOCKS), N_BINS)
    print("\nWhat the model looks at (share of importance):")
    for name, row in zip(BLOCKS, imp):
        print(f"  {name:<18}{row.sum():>6.1%}")
    per_second = imp.sum(0).reshape(-1, 10).sum(1)
    print("  by second:  " + "  ".join(f"{i}-{i + 1}s {v:.0%}" for i, v in enumerate(per_second)))

    OUT.mkdir(exist_ok=True)
    plot_confusion(y_te, pred, sites, acc, OUT / "confusion.png")
    print(f"\nconfusion matrix -> {OUT / 'confusion.png'}")

    # Final model: learn from every trial, for predict.py
    X_all, y_all = build(trials, augment=not args.no_augment)
    final = make_model().fit(X_all, y_all)
    joblib.dump({"model": final, "sites": sites, "test_accuracy": acc}, OUT / "model.joblib")
    print(f"model (trained on all {len(trials)} trials) -> {OUT / 'model.joblib'}")


if __name__ == "__main__":
    main()
