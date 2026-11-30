"""Guess the site for recorded trials with the model train.py saved.

Usage:
    python windows/predict.py data_windows/quiz.jsonl          # every trial in a file
    python windows/predict.py data_windows/quiz.jsonl --last 5 # only the newest 5

Record a "quiz" set with the page's Auto collection: label = quiz, link = any
of the trained sites. The label says nothing about the site, so the model has to
guess; the link saved with each trial is printed next to the guess to check it.
"""

import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from frost_features import ALIASES, features, read_records  # noqa: E402

import joblib  # noqa: E402

MODEL = Path(__file__).resolve().parent / "out" / "model.joblib"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file", help=".jsonl file with 10 s trials")
    ap.add_argument("--last", type=int, default=None, help="only the newest N trials")
    args = ap.parse_args()

    if not MODEL.exists():
        print("No model yet. Run: python windows/train.py")
        sys.exit(1)
    saved = joblib.load(MODEL)
    model = saved["model"]

    recs = [r for r in read_records(args.file) if r.get("trace")]
    recs.sort(key=lambda r: r.get("ts", 0))
    if args.last:
        recs = recs[-args.last:]

    right = known = 0
    for r in recs:
        trace = np.asarray(r["trace"], dtype=float)
        times = np.asarray(r["times"], dtype=float) / 1000
        p = model.predict_proba(features(trace, times)[None])[0]
        order = np.argsort(-p)
        guess = model.classes_[order[0]]
        top3 = ", ".join(f"{model.classes_[i]} {p[i]:.0%}" for i in order[:3])
        url = r.get("url") or "(nothing opened)"
        line = f"guess {guess:<11} [{top3}]   actually: {url}"
        truth = "idle" if not r.get("url") else next(
            (s for s in model.classes_ if s != "idle" and ALIASES.get(s, s) in url.lower()), None)
        if truth is not None:
            known += 1
            right += truth == guess
            line += "   OK" if truth == guess else "   WRONG"
        print(line)
    if known:
        print(f"\n{right}/{known} right ({right / known:.0%})")


if __name__ == "__main__":
    main()
