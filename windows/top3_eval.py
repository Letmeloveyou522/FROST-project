"""발표용 top-3 그래프 (정직한 held-out 버전).

지금 데이터로 공정하게: 사이트별로 시간상 뒤쪽 20%를 테스트로 떼고, 나머지로만 모델을
학습한다. 그다음 '모델이 한 번도 안 본' 테스트 측정 하나씩에 대해, 모델의 Top-3 후보
사이트의 훈련 범위(파란 띠)에 그 측정(주황)을 겹쳐 그린다. 1위 칸에 주황이 잘 들어맞고,
정답 칸은 초록 테두리. 재학습도 새 측정도 필요 없고, 있는 데이터만 쓴다.

사용: python windows/top3_eval.py
출력: windows/out/top3.png
"""

import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "windows"))
from frost_features import BIN_S, N_BINS, features, load_trials  # noqa: E402
from train import build, make_model, split  # noqa: E402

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
    print("Need matplotlib"); sys.exit(1)

OUT = ROOT / "windows" / "out"
CLIP_MS = 2.0
NAMES = {"youtube": "YouTube", "google": "Google", "chatgpt": "ChatGPT", "instagram": "Instagram",
         "coupang": "Coupang", "navermap": "Naver Map", "figma": "Figma", "idle": "idle"}


def sig(trace, times_s):
    tr = np.clip(np.asarray(trace, float), 0, CLIP_MS)
    t = np.asarray(times_s, float)
    keep = (t >= 0) & (t < N_BINS * BIN_S)
    idx = np.minimum((t[keep] / BIN_S).astype(int), N_BINS - 1)
    cnt = np.bincount(idx, minlength=N_BINS)
    s = np.bincount(idx, tr[keep], N_BINS)
    return s / np.maximum(cnt, 1)


def main():
    trials = load_trials(ROOT / "data_windows")
    train, test = split(trials, 0.2)
    print(f"train {len(train)}, test {len(test)} — 학습 중...")
    Xtr, ytr = build(train, augment=True)
    model = make_model().fit(Xtr, ytr)
    classes = list(model.classes_)

    bands = defaultdict(list)
    for t in train:
        bands[t["site"]].append(sig(t["trace"], t["times"]))
    stats = {s: (np.median(v, 0), np.percentile(v, 20, 0), np.percentile(v, 80, 0)) for s, v in bands.items()}

    # 사이트별 테스트 측정 1개씩 (idle 제외: '열린 사이트' 맞히기가 핵심)
    recs = []
    for s in sorted(c for c in classes if c != "idle"):
        cand = [t for t in test if t["site"] == s]
        if cand:
            recs.append(cand[0])

    time = (np.arange(N_BINS) + 0.5) * BIN_S
    rows = len(recs)
    fig, axes = plt.subplots(rows, 3, figsize=(10.5, 2.25 * rows), sharex=True, sharey=True, squeeze=False)
    hits = 0
    for i, t in enumerate(recs):
        x = features(t["trace"], t["times"])
        p = model.predict_proba(x[None])[0]
        order = np.argsort(-p)[:3]
        live = sig(t["trace"], t["times"])
        true = t["site"]
        hits += classes[order[0]] == true
        for j, ci in enumerate(order):
            s = classes[ci]; ax = axes[i][j]
            med, lo, hi = stats[s]
            ax.axvline(2.0, color="#999", ls="--", lw=1)
            ax.fill_between(time, lo, hi, color="#2b6cff", alpha=0.20)
            ax.plot(time, med, color="#2b6cff", lw=1.3)
            ax.plot(time, live, color="#ff7a00", lw=1.7)
            ok = (s == true)
            ax.set_title(f"{['1위','2위','3위'][j]}: {NAMES.get(s, s)}  {round(p[ci]*100)}%",
                         fontsize=11, color="#137a3a" if ok else "#333", fontweight="bold" if ok else "normal")
            if ok:
                for sp in ax.spines.values():
                    sp.set_color("#2bbf5a"); sp.set_linewidth(2.4)
            ax.set_ylim(0, 2.1)
        axes[i][0].set_ylabel(f"실제\n{NAMES.get(true, true)}", fontsize=10)

    fig.suptitle(f"방금 측정 → 모델의 Top-3 (파랑=훈련 범위, 주황=측정)   ·   1위 정답 {hits}/{rows}", fontsize=13)
    fig.supxlabel("시간 (초)  ·  2초에 사이트 열림")
    fig.supylabel("구간 평균 지연시간 (ms)")
    fig.tight_layout(rect=[0, 0, 1, 0.98])
    OUT.mkdir(parents=True, exist_ok=True)
    out = OUT / "top3.png"
    fig.savefig(out, dpi=130)
    print(f"saved: {out}  (1위 정답 {hits}/{rows})")


if __name__ == "__main__":
    main()
