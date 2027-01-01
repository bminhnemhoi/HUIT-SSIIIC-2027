"""Vẽ hai biểu đồ số đo của Chương 4 (cần matplotlib): python bieu_do.py

Hình 4.10: mức hệ thống xếp cho 77 tin S1, đặt cạnh mức theo nhãn (đo ngày 02/01/2027, tính lúc tin đến).
Hình 4.11: tỷ lệ bỏ sót trên 120 ca cấp cứu viết bằng lời thường ngày (specs/007-typed-extraction/research.md R-10).
Số ghi thẳng trong tệp này; đo lại thì sửa ở đây rồi chạy lại.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

OUT = Path(__file__).resolve().parent.parent
INK, MUTED, GRID = "#191919", "#555555", "#d9d9d9"
BLUE, GREY = "#257de0", "#9aa0a6"
CM = 1 / 2.54
plt.rcParams.update(
    {"font.family": "Times New Roman", "font.size": 11, "text.color": INK, "axes.labelcolor": INK}
)

LEVELS = ["P1", "Chờ người duyệt", "P2", "P3"]
S1 = {"P1": [22, 0, 0, 0], "P2": [7, 10, 18, 0], "P3": [3, 4, 1, 12]}
# tên, số ca bỏ sót trên 120, khoảng tin cậy Wilson 95 %
MISSED = [
    ("Quy tắc trước ngày 25/12", 44, 28.6, 45.6),
    ("Quy tắc mới", 23, 13.1, 27.1),
    ("Quy tắc mới và người đọc thứ hai", 10, 4.6, 14.7),
]


def levels() -> None:
    fig, ax = plt.subplots(figsize=(13.5 * CM, 6.2 * CM))
    ramp = LinearSegmentedColormap.from_list("blue", ["#ffffff", "#cfe2f8", BLUE])
    share = [[v / sum(row) for v in row] for row in S1.values()]
    ax.imshow(share, cmap=ramp, vmin=0, vmax=1, aspect="auto")
    for r, (gold, row) in enumerate(S1.items()):
        for c, v in enumerate(row):
            ink = "white" if share[r][c] > 0.75 else INK
            right = LEVELS[c] == gold
            ax.text(
                c,
                r,
                str(v),
                ha="center",
                va="center",
                color=ink,
                fontsize=15 if v else 11,
                fontweight="bold" if right else "normal",
            )
            if right:  # ô đúng mức: khung đậm, để vẫn nhận ra khi in đen trắng
                ax.add_patch(
                    plt.Rectangle((c - 0.47, r - 0.45), 0.94, 0.9, fill=False, edgecolor=INK, linewidth=1.4)
                )
    ax.set_xticks(range(4), LEVELS)
    ax.set_yticks(range(3), [f"{g} ({sum(row)} tin)" for g, row in S1.items()])
    ax.xaxis.tick_top()
    ax.xaxis.set_label_position("top")
    ax.set_xlabel("Mức hệ thống xếp lúc tin đến", labelpad=7)
    ax.set_ylabel("Mức theo nhãn")
    ax.set_xticks([x - 0.5 for x in range(1, 4)], minor=True)
    ax.set_yticks([y - 0.5 for y in range(1, 3)], minor=True)
    ax.grid(which="minor", color="white", linewidth=2)
    ax.tick_params(which="both", length=0)
    for side in ax.spines.values():
        side.set_visible(False)
    fig.tight_layout(pad=0.4)
    fig.savefig(OUT / "h4-10-muc-s1.png", dpi=200)
    plt.close(fig)


def missed() -> None:
    fig, ax = plt.subplots(figsize=(14.5 * CM, 5.0 * CM))
    for i, (_, n, low, high) in enumerate(MISSED):
        pct = n / 120 * 100
        ax.barh(i, pct, height=0.46, color=BLUE if i == 2 else GREY, zorder=2)
        ax.plot([low, high], [i, i], color=INK, linewidth=1.2, zorder=3)
        for x in (low, high):
            ax.plot([x, x], [i - 0.1, i + 0.1], color=INK, linewidth=1.2, zorder=3)
        ax.text(high + 1.1, i, f"{pct:.1f}%".replace(".", ","), va="center", fontweight="bold", fontsize=12)
    ax.set_yticks(range(3), [name for name, *_ in MISSED])
    ax.invert_yaxis()
    ax.set_xlim(0, 54)
    ax.set_xticks([0, 10, 20, 30, 40, 50], ["0", "10%", "20%", "30%", "40%", "50%"])
    ax.set_xlabel("Ca cấp cứu bị xếp P2, P3 (gạch đen: khoảng tin cậy 95%)", color=MUTED)
    ax.grid(axis="x", color=GRID, linewidth=0.7, zorder=0)
    ax.tick_params(length=0)
    for name, side in ax.spines.items():
        side.set_visible(name == "left")
        side.set_color(GRID)
    fig.tight_layout(pad=0.4)
    fig.savefig(OUT / "h4-11-ca-cap-cuu-bi-bo-sot.png", dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    levels()
    missed()
