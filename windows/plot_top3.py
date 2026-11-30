"""발표용: 각 측정의 Top-3 추측을 '그래프로' 보여준다.

측정 1회마다, 모델이 뽑은 1·2·3위 후보 사이트의 '훈련 신호 범위(파란 띠)' 위에
'방금 측정한 신호(주황 선)'를 겹쳐 그린다. 방금 측정이 1위 후보의 띠에 가장 잘
들어맞는 게 보이면, 왜 그렇게 예측했는지 눈으로 설득된다. 정답 사이트 칸은 초록 테두리.

사용:
    python windows/plot_top3.py                          # data_windows/stealth_demo.jsonl
    python windows/plot_top3.py data_windows/quiz.jsonl
출력: windows/out/top3.png
"""

import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "windows"))
from frost_features import ALIASES, BIN_S, N_BINS, features, load_trials, read_records  # noqa: E402

import joblib  # noqa: E402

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
MODEL = OUT / "model.joblib"
CLIP_MS = 2.0
NAMES = {"youtube": "YouTube", "google": "Google", "chatgpt": "ChatGPT", "instagram": "Instagram",
         "coupang": "Coupang", "navermap": "Naver Map", "figma": "Figma", "idle": "idle"}


def sig(trace, times_s):
    """0.1초 구간마다 평균 지연시간(ms). times_s는 초 단위."""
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
    if not MODEL.exists():
        print("No model. Run: python windows/train.py"); sys.exit(1)
    model = joblib.load(MODEL)["model"]
    classes = list(model.classes_)

    file = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data_windows" / "stealth_demo.jsonl"
    if not file.is_absolute():
        file = ROOT / file

    # 사이트별 훈련 신호 범위(ms)
    bands = defaultdict(list)
    for t in load_trials(ROOT / "data_windows"):
        bands[t["site"]].append(sig(t["trace"], t["times"]))
    stats = {s: (np.median(v, 0), np.percentile(v, 20, 0), np.percentile(v, 80, 0)) for s, v in bands.items()}

    recs = [r for r in read_records(file) if r.get("trace") and r.get("times")]
    if not recs:
        print(f"No captures in {file}"); sys.exit(1)

    time = (np.arange(N_BINS) + 0.5) * BIN_S
    ymax = 2.1
    rows = len(recs)
    fig, axes = plt.subplots(rows, 3, figsize=(10.5, 2.3 * rows), sharex=True, sharey=True, squeeze=False)

    for i, r in enumerate(recs):
        ts = np.asarray(r["times"], float) / 1000
        x = features(np.asarray(r["trace"], float), ts)
        p = model.predict_proba(x[None])[0]
        order = np.argsort(-p)[:3]
        live = sig(r["trace"], ts)
        true = site_of_url(r.get("url"), classes)

        for j, ci in enumerate(order):
            s = classes[ci]; ax = axes[i][j]
            med, lo, hi = stats.get(s, (np.zeros(N_BINS),) * 3)
            ax.axvline(2.0, color="#999", ls="--", lw=1)
            ax.fill_between(time, lo, hi, color="#2b6cff", alpha=0.20)
            ax.plot(time, med, color="#2b6cff", lw=1.3)
            ax.plot(time, live, color="#ff7a00", lw=1.7)
            rank = ["1위", "2위", "3위"][j]
            title = f"{rank}: {NAMES.get(s, s)}  {round(p[ci] * 100)}%"
            ok = (s == true)
            ax.set_title(title, fontsize=11, color="#137a3a" if ok else "#333",
                         fontweight="bold" if ok else "normal")
            if ok:
                for sp in ax.spines.values():
                    sp.set_color("#2bbf5a"); sp.set_linewidth(2.4)
            ax.set_ylim(0, ymax)
        axes[i][0].set_ylabel(f"측정 {i + 1}\n실제: {NAMES.get(true, true)}", fontsize=10)

    fig.suptitle("측정 1회 → 모델의 Top-3 후보와 겹쳐보기 (파랑=훈련 범위, 주황=방금 측정)", fontsize=13)
    fig.supxlabel("시간 (초)  ·  2초에 사이트 열림")
    fig.supylabel("구간 평균 지연시간 (ms)")
    fig.tight_layout(rect=[0, 0, 1, 0.98])
    OUT.mkdir(parents=True, exist_ok=True)
    out = OUT / "top3.png"
    fig.savefig(out, dpi=130)
    print(f"saved: {out}")


if __name__ == "__main__":
    main()
