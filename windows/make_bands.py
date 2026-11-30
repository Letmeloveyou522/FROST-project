"""사이트별 '훈련 트래픽 띠'(ms)를 static/bands.json으로 저장한다.

라이브 데모 패널이 이 파일을 읽어, Top-3 후보마다 훈련 범위(파란 띠) 위에
방금 측정(주황)을 겹쳐 그린다. 데이터가 바뀌면 다시 실행.

사용: python windows/make_bands.py
출력: static/bands.json
"""

import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "windows"))
from frost_features import BIN_S, N_BINS, load_trials  # noqa: E402

CLIP_MS = 3.0  # 스파이크를 덜 잘라 훈련 띠에 반영


def sig(trace, times_s):
    tr = np.clip(np.asarray(trace, float), 0, CLIP_MS)
    t = np.asarray(times_s, float)
    keep = (t >= 0) & (t < N_BINS * BIN_S)
    idx = np.minimum((t[keep] / BIN_S).astype(int), N_BINS - 1)
    cnt = np.bincount(idx, minlength=N_BINS)
    s = np.bincount(idx, tr[keep], N_BINS)
    return s / np.maximum(cnt, 1)


def main():
    acc = defaultdict(list)
    for t in load_trials(ROOT / "data_windows"):
        acc[t["site"]].append(sig(t["trace"], t["times"]))
    bands = {}
    for s, v in acc.items():
        a = np.array(v)
        bands[s] = {
            "med": [round(float(x), 3) for x in np.median(a, 0)],
            "lo": [round(float(x), 3) for x in np.percentile(a, 10, 0)],
            "hi": [round(float(x), 3) for x in np.percentile(a, 90, 0)],  # 넓게: 스파이크 포함
            "n": len(v),
        }
    out = ROOT / "static" / "bands.json"
    out.write_text(json.dumps({"bins": N_BINS, "binS": BIN_S, "clipMs": CLIP_MS, "sites": bands}), encoding="utf-8")
    print(f"saved: {out}  ({len(bands)} sites)")


if __name__ == "__main__":
    main()
