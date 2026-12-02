"""Benchmark maps.

Maps A-D (paper Figs 8-11) and the four omega/eta tuning maps (Fig 3) were digitised from the
published figures with tools/digitize_maps.py and stored in vnsba/data/*.txt. Red marker = start,
green marker = goal (paper convention). Random maps are our own addition for multi-seed statistics.
"""
from collections import deque
from pathlib import Path
import numpy as np

DATA = Path(__file__).parent / "data"


def connected(grid, s, g):
    h, w = grid.shape
    seen, q = {s}, deque([s])
    while q:
        x, y = q.popleft()
        if (x, y) == g:
            return True
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                m = (x + dx, y + dy)
                if m not in seen and 0 <= m[0] < w and 0 <= m[1] < h and not grid[m[1], m[0]]:
                    seen.add(m)
                    q.append(m)
    return False


def load(name):
    """-> (grid[y][x], start, goal). Text file: top row = largest y."""
    lines = (DATA / f"{name}.txt").read_text().splitlines()
    hdr = [l for l in lines if l.startswith("# ")]  # grid rows start with '#' but never '# '
    mk = {l.split(":")[0][2:]: tuple(map(int, l.split(":")[1].split())) for l in hdr}
    rows = [l for l in lines if not l.startswith("# ")]
    grid = np.array([[c == "#" for c in r] for r in rows[::-1]], dtype=np.uint8)
    start, goal = mk["red marker (x y)"], mk["green marker (x y)"]
    grid[start[1], start[0]] = grid[goal[1], goal[0]] = 0  # markers always sit on free cells
    return grid, start, goal


def map_a(): return load("A")
def map_b(): return load("B")
def map_c(): return load("C")
def map_d(): return load("D")


MAPS = {"A": map_a, "B": map_b, "C": map_c, "D": map_d}


def tuning_maps():
    """Paper Fig. 3 (a)-(d): simple, centre obstacles, bar-shaped, random 20 %. All 20x20."""
    return [load(f"T{i}") for i in range(1, 5)]


def random_map(n, density, seed):
    """Random n x n map with given obstacle density, start/goal at opposite corners; re-drawn
    (deterministically from `seed`) until start and goal are connected."""
    rng = np.random.default_rng(seed)
    while True:
        g = (rng.random((n, n)) < density).astype(np.uint8)
        g[0, 0] = g[n - 1, n - 1] = 0
        if connected(g, (0, 0), (n - 1, n - 1)):
            return g, (0, 0), (n - 1, n - 1)


for _k, _f in list(MAPS.items()) + [(f"T{i}", (lambda i=i: load(f"T{i}"))) for i in range(1, 5)]:
    _g, _s, _t = _f()
    assert connected(_g, _s, _t), f"map {_k} disconnected"
