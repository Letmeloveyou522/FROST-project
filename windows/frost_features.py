"""Loading traces and turning one 10 s trace into a feature vector.

Shared by train.py and predict.py, so a trace is always described the same way.

A trace is one recording: trace[i] = how long SSD read i took (ms),
times[i] = when read i started (ms since recording began). The site opens
2 s into the recording, so 0-2 s is "before" (the baseline) and 2-10 s is
"while the site loads".
"""

import json
import re
from pathlib import Path

import numpy as np

USE_S = 10.0             # use the first 10 s of every recording
BIN_S = 0.1              # split it into 0.1 s bins -> 100 bins
CLIP_MS = 0.5            # latencies are clipped to this before averaging (one huge spike can't dominate)
SPIKE_MS = (0.5, 2.0)    # count the share of reads slower than these
BASELINE_S = (0.5, 2.0)  # quiet stretch before the site opens, used to normalise
N_BINS = int(round(USE_S / BIN_S))

BLOCKS = ["mean latency", "reads per bin", f"reads > {SPIKE_MS[0]} ms",
          f"reads > {SPIKE_MS[1]} ms", "latency spread"]


def site_of_label(label):
    """'youtube', 'youtube_2', 'youtube_AD' -> 'youtube'. Background runs -> None (skipped)."""
    base = label.lower()
    for _ in range(2):  # suffixes in any order: _2, _v2, _AD, _SE
        base = re.sub(r"_(v?\d+|ad|se)$", "", base)
    # the mac collector names its background runs '<site>_bg_blank', the windows one
    # '<site>_background'. Both are background: without this, 'chatgpt_bg_blank' would
    # become a site of its own.
    if base.endswith("_bg_blank") or base.endswith("_bg") or base.endswith("_background"):
        return None
    # Not training sites: the hidden-iframe demo and quiz/long recordings
    if base in ("stealth_demo", "demo", "quiz") or base.startswith("test"):
        return None
    return {"gpt": "chatgpt"}.get(base, base)


# label -> text in its link, where the label itself is not in the link
ALIASES = {"navermap": "map.naver.com"}


def label_matches_url(site, url):
    """False when the saved link contradicts the label (a typo in the label box)."""
    if site == "idle":
        return not url or url == "about:blank"
    return bool(url) and ALIASES.get(site, site) in url.lower()


def read_records(path):
    """Every record in a .jsonl file (blank lines and '#' comments skipped)."""
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            try:
                yield json.loads(line)
            except ValueError:
                print(f"  [skip] unreadable line in {path}")


def load_trials(data_dir, min_duration_ms=10000):
    """All 10 s trials under data_dir, as dicts: site, trace, times (s), ts, url."""
    trials, mismatched = [], 0
    for path in sorted(Path(data_dir).rglob("*.jsonl")):
        for r in read_records(path):
            site = site_of_label(r.get("label", ""))
            if site is None or not r.get("trace"):
                continue
            if r.get("visits") is not None:      # long recordings are not training trials
                continue
            if (r.get("durationMs") or 0) < min_duration_ms:
                continue
            if not label_matches_url(site, r.get("url")):
                mismatched += 1
                continue
            trace = np.asarray(r["trace"], dtype=float)
            if r.get("times") is not None:
                times = np.asarray(r["times"], dtype=float) / 1000
            else:  # old records without times: assume evenly spaced reads
                times = (np.arange(len(trace)) + 0.5) * (r["durationMs"] / 1000) / len(trace)
            trials.append(dict(site=site, trace=trace, times=times, ts=r.get("ts", 0),
                               url=r.get("url"), file=path.name))
    if mismatched:
        print(f"  [skip] {mismatched} trial(s) whose label does not match the link that was opened")
    return trials


def features(trace, times):
    """500 numbers: 5 measurements x 100 bins of 0.1 s.

    Every measurement is divided by its own baseline (0.5-2 s, before the site
    opens), so a laptop that is a bit faster or slower today still gives the
    same shape. What is left is how the site's page load disturbs the SSD.
    """
    keep = (times >= 0) & (times < USE_S)
    t, lat_raw = times[keep], trace[keep]
    idx = np.minimum((t / BIN_S).astype(int), N_BINS - 1)
    lat = np.clip(lat_raw, 0, CLIP_MS)
    base = slice(int(BASELINE_S[0] / BIN_S), int(BASELINE_S[1] / BIN_S))

    count = np.bincount(idx, minlength=N_BINS).astype(float)       # reads in each bin
    n = np.maximum(count, 1)
    mean = np.bincount(idx, lat, N_BINS) / n                       # mean latency per bin
    base_mean = max(mean[base].mean(), 1e-9)
    rel_mean = mean / base_mean
    rel_count = count / max(count[base].mean(), 1e-9)
    spikes = [np.bincount(idx, lat_raw > thr, N_BINS) / n for thr in SPIKE_MS]
    sd = np.sqrt(np.maximum(np.bincount(idx, lat ** 2, N_BINS) / n - mean ** 2, 0))
    rel_sd = sd / base_mean
    x = np.concatenate([rel_mean, rel_count, *spikes, rel_sd])
    return np.nan_to_num(x, nan=0.0, posinf=0.0, neginf=0.0)


def shifted(trace, times, shift_s):
    """The same trial as if the site had opened shift_s later (training-only augmentation)."""
    return trace, times + shift_s


# --- CNN features (the final model in final_models.ipynb) -------------------
#
# The CNN reads a shorter window described by more measurements: 8 blocks x 50
# bins of 0.1 s over the FIRST 5 s, against features() above which gives 5
# blocks x 100 bins over 10 s. The first five blocks are computed exactly as
# features() computes them (same 0.1 s bins, same 0.5 ms clip, same 0.5-2 s
# baseline), so a 10 s demo trace needs no re-recording: only its first 5 s are
# used. The three extra blocks are what the autoresearch loop added:
#
#   median    the typical read, which a few spikes cannot move. Not clipped: for
#             ~0.5 s after the site opens most reads stall for ~30 ms, where the
#             clipped mean sits at its 0.5 ms cap and tells you nothing more.
#   skewness  3rd moment of the clipped latency: > 0 a tail of slow reads
#             (contention), < 0 a tail of fast reads. 0 for bins with < 3 reads.
#   gradient  how fast the mean latency rises or falls, x baseline per second.
#
# Keep this in step with features() in final_models.ipynb. The exported model
# records its own shape under saved["features"], and server.py refuses to
# predict when that does not match N_FEATURES_CNN.

CNN_USE_S = 5.0                                  # the site opens 2 s in, so this is 2 s before + 3 s after
CNN_N_BINS = int(round(CNN_USE_S / BIN_S))       # 50
CNN_BLOCKS = BLOCKS + ["latency median", "skewness", "gradient"]
N_FEATURES_CNN = len(CNN_BLOCKS) * CNN_N_BINS    # 8 x 50 = 400


def _bin_median(idx, x, n_bins):
    """Median of x in each bin (0 for an empty bin, like the bin means)."""
    xs = x[np.lexsort((x, idx))]           # sorted by bin, then by value
    count = np.bincount(idx, minlength=n_bins)
    start = np.cumsum(count) - count       # where each bin starts in xs
    med = np.zeros(n_bins)
    has = count > 0
    med[has] = (xs[start[has] + (count[has] - 1) // 2] + xs[start[has] + count[has] // 2]) / 2
    return med


def features_cnn(trace, times):
    """400 numbers: 8 measurements x 50 bins of 0.1 s, over the first 5 s.

    Same contract as features(): trace in ms, times in SECONDS since the
    recording began, the site opens 2 s in. Every measurement is divided by its
    own baseline (0.5-2 s), so a faster or slower machine still gives the same
    shape.
    """
    n = CNN_N_BINS
    keep = (times >= 0) & (times < CNN_USE_S)
    t, lat_raw = times[keep], trace[keep]
    idx = np.minimum((t / BIN_S).astype(int), n - 1)
    lat = np.clip(lat_raw, 0, CLIP_MS)
    base = slice(int(BASELINE_S[0] / BIN_S), int(BASELINE_S[1] / BIN_S))

    count = np.bincount(idx, minlength=n).astype(float)        # reads in each bin
    nn = np.maximum(count, 1)
    mean = np.bincount(idx, lat, n) / nn                       # mean latency per bin
    base_mean = max(mean[base].mean(), 1e-9)
    rel_mean = mean / base_mean
    rel_count = count / max(count[base].mean(), 1e-9)
    spikes = [np.bincount(idx, lat_raw > thr, n) / nn for thr in SPIKE_MS]
    sd = np.sqrt(np.maximum(np.bincount(idx, lat ** 2, n) / nn - mean ** 2, 0))
    rel_sd = sd / base_mean

    median = _bin_median(idx, lat_raw, n)                      # raw, not clipped
    rel_median = median / max(median[base].mean(), 1e-9)
    m3 = np.bincount(idx, (lat - mean[idx]) ** 3, n) / nn
    ok = (count >= 3) & (sd > 1e-6)
    skew = np.where(ok, m3 / np.where(ok, sd, 1) ** 3, 0)
    grad = np.gradient(rel_mean, BIN_S)

    x = np.concatenate([rel_mean, rel_count, *spikes, rel_sd, rel_median, skew, grad])
    return np.nan_to_num(x, nan=0.0, posinf=0.0, neginf=0.0)
