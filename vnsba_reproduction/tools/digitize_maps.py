"""One-off helper: recover the paper's grid maps (Figs 3, 8-11) from the published PDF.

    pip install pymupdf pillow
    python tools/digitize_maps.py path/to/sensors-24-06929.pdf

How: render the page at 500 dpi, find the axes frame (long thin lines), split it into N x N
cells, mark a cell as obstacle when >50 % of its inner area has the obstacle colour (grey 76),
and read start/goal from the red/green marker centroids. Output: vnsba/data/<name>.txt
(# = obstacle, . = free, top row = largest y) + a 'start x y' / 'goal x y' header (0-based).
Page numbers / boxes (170-dpi coords) were found by looking at the rendered pages.
"""
import sys
from pathlib import Path
import numpy as np
import pymupdf

DPI = 500
SC = DPI / 170
# name: (pdf page 1-based, box at 170 dpi, N)
PANELS = {
    "A": (10, (405, 345, 675, 565), 20), "B": (11, (405, 205, 680, 435), 40),
    "C": (11, (405, 1230, 680, 1450), 60), "D": (12, (405, 935, 675, 1155), 80),
    "T1": (6, (395, 755, 625, 940), 20), "T2": (6, (625, 755, 855, 940), 20),
    "T3": (6, (855, 755, 1090, 940), 20), "T4": (6, (1090, 755, 1325, 940), 20),
}


def digitize(doc, page, box, n):
    pix = doc[page - 1].get_pixmap(dpi=DPI)
    im = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w, pix.n)[:, :, :3].astype(int)
    x0, y0, x1, y1 = [int(v * SC) for v in box]
    c = im[y0:y1, x0:x1]
    nw = c.sum(2) < 720
    H, W = nw.shape
    rows = [i for i in range(H) if nw.sum(1)[i] > 0.6 * W]
    cols = [i for i in range(W) if nw.sum(0)[i] > 0.6 * H]
    xl, xr, yt, yb = min(cols), max(cols), min(rows), max(rows)
    cw, ch = (xr - xl) / n, (yb - yt) / n
    grey = (abs(c[:, :, 0] - c[:, :, 1]) < 8) & (abs(c[:, :, 1] - c[:, :, 2]) < 8) & (68 <= c[:, :, 0]) & (c[:, :, 0] <= 84)
    grid = np.zeros((n, n), int)
    for r in range(n):
        for k in range(n):
            a, b = int(xl + k * cw + .25 * cw), int(xl + (k + 1) * cw - .25 * cw)
            u, v = int(yt + r * ch + .25 * ch), int(yt + (r + 1) * ch - .25 * ch)
            grid[n - 1 - r, k] = grey[u:v, a:b].mean() > 0.5

    def marker(mask):
        ys, xs = np.where(mask[yt:yb + 1, xl:xr + 1])
        return int(xs.mean() // cw), int(n - 1 - ys.mean() // ch)
    red = (c[:, :, 0] > 200) & (c[:, :, 1] < 60) & (c[:, :, 2] < 60)
    green = (c[:, :, 1] > 200) & (c[:, :, 0] < 80) & (c[:, :, 2] < 80)
    return grid, marker(red), marker(green)


if __name__ == "__main__":
    doc = pymupdf.open(sys.argv[1])
    out = Path(__file__).resolve().parents[1] / "vnsba" / "data"
    out.mkdir(exist_ok=True)
    for name, (pg, box, n) in PANELS.items():
        g, red, green = digitize(doc, pg, box, n)
        lines = ["".join("#" if v else "." for v in g[n - 1 - i]) for i in range(n)]
        (out / f"{name}.txt").write_text(f"# red marker (x y): {red[0]} {red[1]}\n# green marker (x y): {green[0]} {green[1]}\n"
                                         + "\n".join(lines) + "\n")
        print(name, n, "red", red, "green", green, "obstacle %", round(100 * g.mean(), 1))
