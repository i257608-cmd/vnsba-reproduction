"""Schematic figures for the report (neighbourhoods, pipeline, digitisation check).
    python make_figures.py [path/to/sensors-24-06929.pdf]    # pdf only needed for digitisation_check.png"""
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as pa
import numpy as np

from vnsba.maps import MAPS
from vnsba.runner import OUT

FIG = OUT / "figures"
FIG.mkdir(exist_ok=True)


def neighbourhoods():
    fig, axs = plt.subplots(1, 3, figsize=(7.2, 2.6))
    ring = [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if (dx, dy) != (0, 0)]
    cases = [("(a) 8-neighbourhood", [], None),
             ("(b) 13: target in quadrant", [(2, 0), (2, 1), (2, 2), (1, 2), (0, 2)], (1, 1)),
             ("(c) 11: target on axis", [(2, 0), (3, 0), (4, 0)], (1, 0))]
    for ax, (title, extra, tgt) in zip(axs, cases):
        for dx, dy in ring:
            ax.add_patch(pa.Rectangle((dx - .5, dy - .5), 1, 1, fc="#d9d9d9", ec="k", lw=.6))
        for dx, dy in extra:
            ax.add_patch(pa.Rectangle((dx - .5, dy - .5), 1, 1, fc="#6baed6", ec="k", lw=.6))
        ax.add_patch(pa.Rectangle((-.5, -.5), 1, 1, fc="#2ca25f", ec="k", lw=.6))
        if tgt:
            ax.annotate("", xy=(tgt[0] * 3.2, tgt[1] * 3.2), xytext=(0, 0), arrowprops=dict(arrowstyle="->", color="r"))
            ax.text(tgt[0] * 3.3, tgt[1] * 3.3 + .2, "target", color="r", fontsize=7)
        ax.set_xlim(-2, 5); ax.set_ylim(-2.5, 4.5); ax.set_aspect("equal"); ax.axis("off"); ax.set_title(title, fontsize=8)
    fig.tight_layout(); fig.savefig(FIG / "neighbourhoods.png", dpi=200); plt.close(fig)


def pipeline():
    """Fig. 2. Same layout as results/figures/pipeline.drawio (draw.io source); text fit is asserted."""
    steps = [(40, 60, "#d5e8d4", "#82b366", "1. Map + start/goal", ["binary grid, integral image"]),
             (240, 60, "#dae8fc", "#6c8ebf", "2. Bidirectional search", ["8-11-13 neighbours", r"$h = e^{\rho}(\omega d_1 + \eta d_2)$"]),
             (440, 60, "#dae8fc", "#6c8ebf", "3. Meeting node", ["join forward + backward", "chains"]),
             (440, 180, "#dae8fc", "#6c8ebf", "4. Prune turns", ["line of sight (Bresenham)"]),
             (240, 180, "#e1d5e7", "#9673a6", "5. Spline smoothing", ["cubic spline at each turn"]),
             (40, 180, "#d5e8d4", "#82b366", "6. Final path", ["length, turns, angles"])]
    W, H = 170, 70
    fig, ax = plt.subplots(figsize=(3.5, 1.45))
    fig.subplots_adjust(0, 0, 1, 1)  # axes fill the figure, so text size is relative to box size
    ax.set_xlim(20, 630); ax.set_ylim(265, 45); ax.axis("off")
    texts = []
    for x, y, fc, ec, title, lines in steps:
        ax.add_patch(pa.FancyBboxPatch((x, y), W, H, boxstyle="round,pad=0,rounding_size=8", fc=fc, ec=ec, lw=1))
        texts.append((ax.text(x + W / 2, y + 22, title, ha="center", va="center", fontsize=5.4, fontweight="bold"), x, y))
        for k, l in enumerate(lines):
            texts.append((ax.text(x + W / 2, y + 40 + 14 * k, l, ha="center", va="center", fontsize=4.6), x, y))
    for (x0, y0, x1, y1) in [(210, 95, 240, 95), (410, 95, 440, 95), (525, 130, 525, 180), (440, 215, 410, 215), (240, 215, 210, 215)]:
        ax.annotate("", xy=(x1, y1), xytext=(x0, y0), arrowprops=dict(arrowstyle="-|>", color="#6c8ebf", lw=1))
    fig.canvas.draw()
    inv = ax.transData.inverted()
    for t, x, y in texts:  # every label must lie inside its box
        bb = t.get_window_extent()
        (l, b), (r, tp) = inv.transform((bb.x0, bb.y0)), inv.transform((bb.x1, bb.y1))
        assert x + 3 <= min(l, r) and max(l, r) <= x + W - 3 and y + 3 <= min(b, tp) and max(b, tp) <= y + H - 3, f"text overflows box: {t.get_text()}"
    fig.savefig(FIG / "pipeline.png", dpi=300, bbox_inches="tight"); plt.close(fig)


def digitisation_check(pdf):
    import pymupdf
    sys.path.insert(0, str(OUT.parent / "tools"))
    from digitize_maps import PANELS, DPI, SC
    doc = pymupdf.open(pdf)
    fig, axs = plt.subplots(2, 4, figsize=(11, 5.6))
    for j, k in enumerate("ABCD"):
        pg, box, n = PANELS[k]
        pix = doc[pg - 1].get_pixmap(dpi=DPI)
        im = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w, pix.n)[:, :, :3]
        x0, y0, x1, y1 = [int(v * SC) for v in box]
        axs[0, j].imshow(im[y0:y1, x0:x1]); axs[0, j].set_title(f"paper, map {k}", fontsize=8)
        g, s, t = MAPS[k]()
        axs[1, j].imshow(g, cmap="Greys", origin="lower"); axs[1, j].plot(*s, "ro"); axs[1, j].plot(*t, "gs")
        axs[1, j].set_title(f"digitised, map {k}", fontsize=8)
        for a in axs[:, j]: a.set_xticks([]); a.set_yticks([])
    fig.tight_layout(); fig.savefig(FIG / "digitisation_check.png", dpi=150); plt.close(fig)


if __name__ == "__main__":
    neighbourhoods(); pipeline()
    if len(sys.argv) > 1:
        digitisation_check(sys.argv[1])
    print("figures ->", FIG)
