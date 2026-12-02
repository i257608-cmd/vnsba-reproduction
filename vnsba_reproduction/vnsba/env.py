"""Grid environment: obstacle lookup, line-of-sight, obstacle density, distance switch."""
import math
import numpy as np


class Env:
    """grid[y][x]: 0 = free, 1 = obstacle (paper Sec. 2). Nodes are (x, y) tuples."""

    def __init__(self, grid):
        self.grid = np.asarray(grid, dtype=np.uint8)
        self.h, self.w = self.grid.shape
        self.g = self.grid.tolist()  # plain lists: much faster than numpy scalar indexing
        ii = np.zeros((self.h + 1, self.w + 1), dtype=np.int64)
        ii[1:, 1:] = self.grid.cumsum(0).cumsum(1)  # integral image -> O(1) rectangle sums
        self.ii = ii.tolist()

    def free(self, x, y):
        return 0 <= x < self.w and 0 <= y < self.h and not self.g[y][x]

    def los(self, a, b):
        """Bresenham line of sight: True if no obstacle cell lies on segment a-b."""
        x0, y0 = int(round(a[0])), int(round(a[1]))
        x1, y1 = int(round(b[0])), int(round(b[1]))
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x1 > x0 else -1
        sy = 1 if y1 > y0 else -1
        err = dx - dy
        while True:
            if not self.free(x0, y0):
                return False
            if x0 == x1 and y0 == y1:
                return True
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def density(self, a, b):
        """Obstacle density (rho) inside the rectangle spanned by a and b (Eq. 6)."""
        x0, x1 = sorted((a[0], b[0]))
        y0, y1 = sorted((a[1], b[1]))
        ii = self.ii
        n = ii[y1 + 1][x1 + 1] - ii[y0][x1 + 1] - ii[y1 + 1][x0] + ii[y0][x0]
        return n / ((x1 - x0 + 1) * (y1 - y0 + 1))

    def dist(self, a, b):
        """Paper Sec. 2: Euclidean if the straight line is clear, else Manhattan."""
        dx, dy = abs(a[0] - b[0]), abs(a[1] - b[1])
        if self.los(a, b):
            return math.hypot(dx, dy)
        return dx + dy
