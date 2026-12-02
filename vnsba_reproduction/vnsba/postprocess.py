"""Path pruning (paper Sec. 3.3) and local cubic-spline smoothing (Sec. 3.4)."""
import math
import numpy as np
from scipy.interpolate import CubicSpline


def prune(env, path):
    """Greedy turn removal: from the anchor, walk forward while the straight line
    anchor->node is obstacle free; keep the last reachable node as the next anchor."""
    out, a = [path[0]], 0
    while a < len(path) - 1:
        j = a + 1
        while j + 1 < len(path) and env.los(path[a], path[j + 1]):
            j += 1
        out.append(path[j])
        a = j
    return out


def _unit(a, b):
    d = math.hypot(b[0] - a[0], b[1] - a[1])
    return ((b[0] - a[0]) / d, (b[1] - a[1]) / d), d


def _curve_ok(env, pts):
    return all(env.free(int(round(x)), int(round(y))) for x, y in pts) and \
        all(env.los(p, q) for p, q in zip(pts, pts[1:]))


def smooth(env, poly, samples=15):
    """At every turn pick P1..P4 on the two legs (turn vertex itself excluded, per
    paper), fit a cubic spline through them, and keep it only if collision free."""
    if len(poly) < 3:
        return list(poly)
    out = [poly[0]]
    for i in range(1, len(poly) - 1):
        a, v, b = poly[i - 1], poly[i], poly[i + 1]
        ua, la = _unit(v, a)
        ub, lb = _unit(v, b)
        d = min(1.5, 0.25 * min(la, lb))  # <=1/4 of a leg, so neighbouring turns never overlap
        ctrl = [(v[0] + ua[0] * k * d, v[1] + ua[1] * k * d) for k in (2, 1)] + \
               [(v[0] + ub[0] * k * d, v[1] + ub[1] * k * d) for k in (1, 2)]
        c = np.array(ctrl)
        t = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(c, axis=0).T))])
        cs = CubicSpline(t, c, bc_type="natural")
        pts = [tuple(p) for p in cs(np.linspace(0, t[-1], samples))]
        out += pts if _curve_ok(env, pts) else [v]
    out.append(poly[-1])
    return out


def length(poly):
    return sum(math.hypot(q[0] - p[0], q[1] - p[1]) for p, q in zip(poly, poly[1:]))


def turn_stats(poly, eps=1e-9):
    """(#turns, sum of |heading change| in degrees) after dropping collinear points."""
    pts = [poly[0]]
    for p in poly[1:]:
        if p != pts[-1]:
            pts.append(p)
    turns, total = 0, 0.0
    for a, b, c in zip(pts, pts[1:], pts[2:]):
        h1 = math.atan2(b[1] - a[1], b[0] - a[0])
        h2 = math.atan2(c[1] - b[1], c[0] - b[0])
        d = abs(math.degrees((h2 - h1 + math.pi) % (2 * math.pi) - math.pi))
        if d > 1e-6:
            turns += 1
            total += d
    return turns, total
