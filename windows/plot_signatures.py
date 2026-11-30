"""Draw each site's average SSD-timing 'signature' — the persuasive slide.

For every site it averages the 100-bin normalised curves over all its trials and
plots them, so the audience sees that each website disturbs the SSD in a
visibly different shape (that is why the model can tell them apart). The site
opens at 2 s (dashed line); before that every curve sits near the baseline (1.0).

Usage:
    python windows/plot_signatures.py                 # data_windows
    python windows/plot_signatures.py --data data     # another folder

Output: windows/out/signatures.png
"""

import argparse
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "windows"))
from frost_features import BIN_S, N_BINS, features, load_trials  # noqa: E402

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    # 한글이 깨지지 않도록 Windows 기본 한글 폰트 사용
    for _f in ("Malgun Gothic", "맑은 고딕", "Gulim", "Dotum"):
        try:
            matplotlib.font_manager.findfont(_f, fallback_to_default=False)
            plt.rcParams["font.family"] = _f
            break
        except Exception:
            continue
    plt.rcParams["axes.unicode_minus"] = False
except ImportError:
    print("Need matplotlib: python -m pip install matplotlib")
    sys.exit(1)

OUT = ROOT / "windows" / "out"
NAMES = {"youtube": "YouTube", "google": "Google", "chatgpt": "ChatGPT", "instagram": "Instagram",
         "coupang": "Coupang", "navermap": "Naver Map", "figma": "Figma", "idle": "idle (아무것도 안 열림)"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data_windows")
    args = ap.parse_args()
    data_dir = Path(args.data)
    if not data_dir.is_absolute():
        data_dir = ROOT / data_dir

    trials = load_trials(data_dir)
    if not trials:
        print(f"No trials in {data_dir}. Collect data first.")
        sys.exit(1)

    # average the mean-latency curve (first 100 features) and read-count curve (next 100) per site
    mean_by, count_by = defaultdict(list), defaultdict(list)
    for t in trials:
        x = features(t["trace"], t["times"])
        mean_by[t["site"]].append(x[:N_BINS])
        count_by[t["site"]].append(x[N_BINS:2 * N_BINS])
    sites = sorted(mean_by, key=lambda s: (s != "idle", s))
    time = (np.arange(N_BINS) + 0.5) * BIN_S

    # ---- Figure 1: small multiples, one site per panel ----
    cols = 4
    rows = (len(sites) + cols - 1) // cols
    fig, axes = plt.subplots(rows, cols, figsize=(3.1 * cols, 2.4 * rows), sharex=True, sharey=True)
    axes = np.array(axes).reshape(-1)
    ymax = max(np.mean(mean_by[s], 0).max() for s in sites) * 1.1
    for ax, s in zip(axes, sites):
        curve = np.mean(mean_by[s], 0)
        ax.axvline(2.0, color="#b79cff", ls="--", lw=1)
        ax.axhline(1.0, color="#bbb", ls=":", lw=0.8)
        ax.plot(time, curve, color="#2b6cff", lw=1.8)
        ax.fill_between(time, 1, curve, where=curve >= 1, color="#2b6cff", alpha=0.12)
        ax.set_title(f"{NAMES.get(s, s)}  (n={len(mean_by[s])})", fontsize=10)
        ax.set_ylim(0, ymax)
    for ax in axes[len(sites):]:
        ax.axis("off")
    fig.suptitle("사이트별 SSD 타이밍 신호 (2초에 열림, 기준값=1)", fontsize=13)
    fig.supxlabel("시간 (초)")
    fig.supylabel("평균 지연시간 (× 기준값)")
    fig.tight_layout(rect=[0, 0, 1, 0.97])
    OUT.mkdir(parents=True, exist_ok=True)
    p1 = OUT / "signatures.png"
    fig.savefig(p1, dpi=130)
    plt.close(fig)

    # ---- Figure 2: all sites overlaid, one glance ----
    fig, ax = plt.subplots(figsize=(8, 4.5))
    cmap = plt.get_cmap("tab10")
    for i, s in enumerate(sites):
        ax.plot(time, np.mean(mean_by[s], 0), lw=2, color=cmap(i), label=f"{NAMES.get(s, s)}")
    ax.axvline(2.0, color="#777", ls="--", lw=1)
    ax.axhline(1.0, color="#bbb", ls=":", lw=0.8)
    ax.set(xlabel="시간 (초)", ylabel="평균 지연시간 (× 기준값)",
           title="사이트마다 신호 모양이 다르다 (겹쳐 보기)")
    ax.legend(fontsize=9, ncol=2)
    fig.tight_layout()
    p2 = OUT / "signatures_overlay.png"
    fig.savefig(p2, dpi=130)
    plt.close(fig)

    print(f"saved:\n  {p1}\n  {p2}")


if __name__ == "__main__":
    main()
