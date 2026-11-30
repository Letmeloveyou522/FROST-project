"""Find website visits inside a long recording and name each site.

The model only knows 10 s windows where a site opens at 2 s. So we slide a 10 s
window along the long trace, ask the model at every 0.1 s step, and keep the
windows where "something opened" (score = 1 - P(idle)) is high. Overlapping
peaks are merged (a visit can't be within MIN_GAP_S of another).

Usage:
    python windows/detect_long.py data_windows/demo_long.jsonl

A long recording made with the demo (or index.html's "Long recording") also
stores the REAL visits (rec['visits']) as ground truth, so the script scores
its detections against them.
"""

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "windows"))
from frost_features import ALIASES, USE_S, features, read_records  # noqa: E402

import joblib  # noqa: E402

MODEL = ROOT / "windows" / "out" / "model.joblib"
STEP_S = 0.1       # window slides this far each step
MIN_GAP_S = 8.0    # two visits must be at least this far apart
THRESHOLD = 0.5    # minimum "something opened" score to count
OPEN_S = 2.0       # a site opens this far into a training window
MATCH_TOL_S = 2.5  # a detection matches a real visit within this many seconds


def window(trace, times, t0):
    lo, hi = np.searchsorted(times, [t0, t0 + USE_S])
    return trace[lo:hi], times[lo:hi] - t0


def site_of_url(url, sites):
    u = (url or "").lower()
    for s in sites:
        if s != "idle" and ALIASES.get(s, s) in u:
            return s
    return None


def find_visits(trace, times, model):
    sites = list(model.classes_)
    idle_i = sites.index("idle") if "idle" in sites else -1
    last = times[-1] if len(times) else 0
    starts = np.arange(0, max(last - USE_S, 0) + STEP_S / 2, STEP_S)
    if len(starts) == 0:
        return []
    X = np.stack([features(*window(trace, times, t0)) for t0 in starts])
    X = np.nan_to_num(X, nan=0.0, posinf=0.0, neginf=0.0)
    P = model.predict_proba(X)
    score = (1 - P[:, idle_i]) if idle_i >= 0 else P.max(1)
    Q = P.copy()
    if idle_i >= 0:
        Q[:, idle_i] = 0

    chosen = []
    for i in np.argsort(-score):
        if score[i] < THRESHOLD:
            break  # sorted high -> low, nothing left clears the bar
        if any(abs(starts[i] - starts[j]) < MIN_GAP_S for j in chosen):
            continue
        chosen.append(i)
    visits = []
    for i in sorted(chosen, key=lambda i: starts[i]):
        j = int(np.argmax(Q[i]))
        visits.append({"t": float(starts[i] + OPEN_S), "site": sites[j],
                       "score": float(score[i]), "conf": float(Q[i, j])})
    return visits


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    if not MODEL.exists():
        print("No model yet. Run: python windows/train.py")
        sys.exit(1)
    model = joblib.load(MODEL)["model"]
    sites = list(model.classes_)

    for rec in read_records(sys.argv[1]):
        if not rec.get("trace") or not rec.get("times"):
            continue
        trace = np.asarray(rec["trace"], float)
        times = np.asarray(rec["times"], float) / 1000
        dur = times[-1] if len(times) else 0
        dets = find_visits(trace, times, model)

        print(f"\n{'=' * 64}\nRecording: {dur:.0f} s, {len(trace)} reads")
        print(f"Model found {len(dets)} visit(s):")
        for v in dets:
            print(f"  {v['t']:6.1f} s  ->  {v['site']:<10} (score {v['score']:.2f}, conf {v['conf']:.0%})")

        truth = rec.get("visits")
        if not truth:
            print("  (no ground truth stored in this recording)")
            continue

        # Ground truth: real visits whose site the model could possibly name
        real = []
        for v in truth:
            s = site_of_url(v.get("url"), sites)
            if s:
                real.append({"t": v["t"] / 1000, "site": s, "url": v["url"], "by": v.get("by")})
        print(f"\nReal visits ({len(real)}):")
        hits = 0
        used = [False] * len(dets)
        for r in sorted(real, key=lambda r: r["t"]):
            # nearest unused detection in time
            best, bi = MATCH_TOL_S + 1, -1
            for i, d in enumerate(dets):
                if not used[i] and abs(d["t"] - r["t"]) < best:
                    best, bi = abs(d["t"] - r["t"]), i
            if bi >= 0 and best <= MATCH_TOL_S:
                used[bi] = True
                ok = dets[bi]["site"] == r["site"]
                hits += ok
                mark = "OK" if ok else f"WRONG (said {dets[bi]['site']})"
                print(f"  {r['t']:6.1f} s  {r['site']:<10} ({r['by']})  -> detected {dets[bi]['t']:.1f}s  {mark}")
            else:
                print(f"  {r['t']:6.1f} s  {r['site']:<10} ({r['by']})  -> MISSED")
        extra = used.count(False)
        print(f"\n  {hits}/{len(real)} visits found and named correctly; {extra} false alarm(s).")


if __name__ == "__main__":
    main()
