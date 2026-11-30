"""훈련시켜둔 평균 신호 vs 방금 측정한 트래픽 — 겹쳐 그리기.

각 라이브 측정(기본: data_windows/stealth_demo.jsonl)에 대해,
그 사이트의 '훈련 평균 신호'(파란 음영)와 '방금 측정한 신호'(주황 선)를 겹쳐 그린다.
두 선이 비슷하면 "방금 간 트래픽이 훈련해둔 그 사이트와 같은 모양"이라는 걸 눈으로 보여준다.

사용:
    python windows/plot_live_vs_trained.py
    python windows/plot_live_vs_trained.py data_windows/stealth_demo.jsonl
출력: windows/out/live_vs_trained.png
"""

import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "windows"))
from frost_features import ALIASES, BIN_S, N_BINS, features, load_trials, read_records  # noqa: E402

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    for _f in ("Malgun Gothic", "맑은 고딕", "Gulim"):
        try:
            matplotlib.font_manager.findfont(_f, fallback_to_default=False)
            plt.rcParams["font.family"] = _f; break
        except Exception:
            continue
    plt.rcParams["axes.unicode_minus"] = False
except ImportError:
    print("Need matplotlib: python -m pip install matplotlib"); sys.exit(1)

OUT = ROOT / "windows" / "out"
NAMES = {"youtube": "YouTube", "google": "Google", "chatgpt": "ChatGPT", "instagram": "Instagram",
         "coupang": "Coupang", "navermap": "Naver Map", "figma": "Figma", "idle": "idle"}


CLIP_MS = 2.0  # 스파이크를 더 살려 사이트별 차이가 보이게(0.5면 다들 비슷한 혹처럼 보임)


def sig(trace, times_s):
    """0.1초 구간마다 평균 지연시간(ms). times_s는 초 단위. 정규화 없이 원래 ms로 비교."""
    tr = np.clip(np.asarray(trace, float), 0, CLIP_MS)
    t = np.asarray(times_s, float)
    keep = (t >= 0) & (t < N_BINS * BIN_S)
    idx = np.minimum((t[keep] / BIN_S).astype(int), N_BINS - 1)
    cnt = np.bincount(idx, minlength=N_BINS)
    s = np.bincount(idx, tr[keep], N_BINS)
    return s / np.maximum(cnt, 1)


def site_of_url(url, sites):
    u = (url or "").lower()
    for s in sites:
        if s != "idle" and ALIASES.get(s, s) in u:
            return s
    return None


def main():
    live_path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data_windows" / "stealth_demo.jsonl"
    if not live_path.is_absolute():
        live_path = ROOT / live_path

    # 훈련 평균 신호(사이트별)
    trials = load_trials(ROOT / "data_windows")
    trained = defaultdict(list)
    for t in trials:
        trained[t["site"]].append(sig(t["trace"], t["times"]))
    sites = list(trained)  # trained[s] = 그 사이트의 개별 측정 신호 리스트(각각 뾰족함)

    # 라이브 측정
    live = []
    for r in read_records(live_path):
        if not r.get("trace") or not r.get("times"):
            continue
        s = site_of_url(r.get("url"), sites)
        if s:
            live.append((s, sig(r["trace"], np.asarray(r["times"], float) / 1000)))  # 기록은 ms -> 초
    if not live:
        print(f"No usable live captures in {live_path}"); sys.exit(1)

    # 사이트별: 개별 측정들의 중앙값 + 20~80% 범위(띠). 띠 = 개별 측정이 실제로 퍼진 폭.
    stats = {s: (np.median(v, 0), np.percentile(v, 20, 0), np.percentile(v, 80, 0)) for s, v in trained.items()}

    time = (np.arange(N_BINS) + 0.5) * BIN_S
    cols = min(3, len(live))
    rows = (len(live) + cols - 1) // cols
    fig, axes = plt.subplots(rows, cols, figsize=(4.2 * cols, 2.8 * rows), sharex=True, sharey=True)
    axes = np.array(axes).reshape(-1)
    ymax = max(max(stats[s][2].max(), curve.max()) for s, curve in live) * 1.15
    for ax, (s, curve) in zip(axes, live):
        med, lo, hi = stats[s]
        ax.axvline(2.0, color="#999", ls="--", lw=1)
        ax.fill_between(time, lo, hi, color="#2b6cff", alpha=0.20, label=f"훈련 {len(trained[s])}회 범위")
        ax.plot(time, med, color="#2b6cff", lw=1.5, label="훈련 중앙값")
        ax.plot(time, curve, color="#ff7a00", lw=1.8, label="방금 측정 1회")
        ax.set_title(f"실제: {NAMES.get(s, s)}", fontsize=11)
        ax.set_ylim(0, ymax)
        ax.legend(fontsize=8, loc="upper right")
    for ax in axes[len(live):]:
        ax.axis("off")
    fig.suptitle("훈련해둔 트래픽(개별 측정 범위) vs 방금 측정한 트래픽(1회)", fontsize=14)
    fig.supxlabel("시간 (초)  ·  2초에 사이트 열림")
    fig.supylabel("구간 평균 지연시간 (ms)")
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / "live_vs_trained.png"
    fig.savefig(p, dpi=130)
    print(f"saved: {p}")


if __name__ == "__main__":
    main()
