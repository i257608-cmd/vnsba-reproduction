"""Five planners compared in the paper.

All use the same open-list structure (binary heap, f fixed when a node is pushed) so
that timing differences come from the algorithms, not from data-structure choices.
`rekey=True` (ablation only) instead re-scores the whole open list on every pop.

  astar            traditional A*                                  (paper Sec. 2)
  improved_astar   weighted A* stand-in for ref [28]               (ASSUMPTION)
  ba_star          plain bidirectional A*                          (Sec. 3.2)
  improved_ba      alternating bidirectional A*, ref [29]          (Sec. 4, approximated)
  vns_ba           VNS-BA*: 8-11-13 + new heuristic + pruning + spline
"""
import heapq
import itertools
import math
import time
from dataclasses import dataclass, field

from .env import Env
from .postprocess import prune, smooth

D8 = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)]


@dataclass
class Result:
    name: str
    found: bool
    path: list = field(default_factory=list)      # raw node path
    final: list = field(default_factory=list)     # polyline used for turn metrics
    curve: list = field(default_factory=list)     # polyline used for length (smoothed for VNS-BA*)
    expanded: int = 0
    seconds: float = 0.0          # search + post-processing
    search_seconds: float = 0.0   # search only
    generated: int = 0  # distinct nodes ever put in an open list (closer to what the paper's figures colour)
    evals: int = 0      # heuristic evaluations (cost driver for run time)


# ---------------------------------------------------------------- neighbourhoods
def n8(env, n, target=None):
    x, y = n
    for dx, dy in D8:
        if env.free(x + dx, y + dy):
            yield (x + dx, y + dy), math.hypot(dx, dy)


def n8_11_13(env, n, target):
    """Adaptive 8-11-13 neighbourhood (paper Sec. 3.1).

    Obstacle in the 8-ring (or off-map) -> plain 8-neighbourhood.
    Else target on an axis through n -> +3 nodes along it (11-neighbourhood).
    Else target in a quadrant -> +5 nodes on the outer ring facing it (13-neighbourhood).
    The paper does not list the 5 cells exactly; see README (assumption A2).
    """
    x, y = n
    yield from n8(env, n)
    if not all(env.free(x + dx, y + dy) for dx, dy in D8):
        return
    vx, vy = target[0] - x, target[1] - y
    if vx == 0 and vy == 0:
        return
    sx = (vx > 0) - (vx < 0)
    sy = (vy > 0) - (vy < 0)
    if vx == 0 or vy == 0:
        for k in (2, 3, 4):
            m = (x + k * sx, y + k * sy)
            if not env.free(*m):
                break  # intermediate cells must be free too
            yield m, float(k)
    else:
        for dx, dy in ((2 * sx, 0), (2 * sx, sy), (2 * sx, 2 * sy), (sx, 2 * sy), (0, 2 * sy)):
            if env.free(x + dx, y + dy):
                yield (x + dx, y + dy), math.hypot(dx, dy)


# ---------------------------------------------------------------- heuristics
def h_euclid(env, a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def make_vns_heuristic(omega=0.5, eta=0.5, use_density=True):
    """Eq. 5-6: h = e^rho * (omega*d(n,opp_current) + eta*d(n,opp_start)).
    use_density=False drops the e^rho factor (ablation only)."""
    def h(env, n, opp_cur, opp_start):
        p = omega * env.dist(n, opp_cur) + eta * env.dist(n, opp_start)
        return (math.exp(env.density(n, opp_cur)) if use_density else 1.0) * p
    return h


def h_improved_ba(env, n, opp_cur, opp_start):
    return math.exp(env.density(n, opp_cur)) * env.dist(n, opp_cur)


def h_ba(env, n, opp_cur, opp_start):
    return h_euclid(env, n, opp_start)  # classic BA*: aim at the opposite start


# ---------------------------------------------------------------- search cores
class _Side:
    def __init__(self, start):
        self.start = start
        self.cur = start
        self.g = {start: 0.0}
        self.parent = {start: None}
        self.open = {start}
        self.closed = set()
        self.heap = []
        self.fk = {}
        self.tie = itertools.count()

    def push(self, n, f):
        self.fk[n] = f
        heapq.heappush(self.heap, (f, next(self.tie), n))

    def pop(self, key, rekey):
        """Return the open node with minimum f (None if open list empty)."""
        if rekey:
            return min(self.open, key=key) if self.open else None
        while self.heap:
            f, _, n = heapq.heappop(self.heap)
            if n in self.open and f == self.fk[n]:
                return n
        return None

    def chain(self, n):
        out = []
        while n is not None:
            out.append(n)
            n = self.parent[n]
        return out[::-1]  # start ... n


def _unidirectional(env, S, G, weight=1.0):
    side = _Side(S)
    side.push(S, 0.0)
    calls = [0]

    def f(m):
        calls[0] += 1
        return side.g[m] + weight * h_euclid(env, m, G)
    while side.open:
        n = side.pop(f, False)
        if n == G:
            return side.chain(n), len(side.closed) + 1, calls[0], len(side.g)
        side.open.discard(n)
        side.closed.add(n)
        for m, c in n8(env, n):
            ng = side.g[n] + c
            if m not in side.closed and ng < side.g.get(m, math.inf):
                side.g[m], side.parent[m] = ng, n
                side.open.add(m)
                side.push(m, f(m))
    return None, len(side.closed), calls[0], len(side.g)


def _bidirectional(env, S, G, neigh, heur, rekey=False):
    """Forward/backward searches expanded alternately; stop when a generated or
    popped node is already known to the opposite search, then splice the chains."""
    F, B = _Side(S), _Side(G)
    F.push(S, 0.0); B.push(G, 0.0)
    sides, turn, meet, calls = (F, B), 0, None, [0]
    while meet is None and (F.open or B.open):
        side, other = sides[turn], sides[1 - turn]
        turn ^= 1
        if not side.open:
            continue
        def f(m):
            calls[0] += 1
            return side.g[m] + heur(env, m, other.cur, other.start)
        n = side.pop(f, rekey)
        if n is None:
            continue
        side.open.discard(n)
        side.closed.add(n)
        side.cur = n
        if n in other.g:
            meet = n
            break
        for m, c in neigh(env, n, other.cur):
            ng = side.g[n] + c
            if m in side.closed or ng >= side.g.get(m, math.inf):
                continue
            side.g[m], side.parent[m] = ng, n
            side.open.add(m)
            side.push(m, f(m))
            if m in other.g:
                meet = m
                break
    expanded = len(F.closed) + len(B.closed)
    if meet is None:
        return None, expanded, calls[0], len(F.g) + len(B.g)
    return F.chain(meet) + B.chain(meet)[::-1][1:], expanded, calls[0], len(F.g) + len(B.g)


# ---------------------------------------------------------------- public API
def _run(name, env, S, G, core, post):
    t0 = time.perf_counter()
    path, expanded, evals, gen = core()
    t1 = time.perf_counter()
    if path is None:
        return Result(name, False, expanded=expanded, seconds=t1 - t0, search_seconds=t1 - t0, evals=evals, generated=gen)
    final, curve = post(path)
    return Result(name, True, path, final, curve, expanded, time.perf_counter() - t0, t1 - t0, gen, evals)


def _raw(path):
    return path, path


def astar(env, S, G):
    return _run("A*", env, S, G, lambda: _unidirectional(env, S, G), _raw)


def improved_astar(env, S, G, weight=1.5):  # weight: config.json -> improved_astar_weight
    return _run("Improved A* [28]", env, S, G, lambda: _unidirectional(env, S, G, weight), _raw)


def ba_star(env, S, G):
    return _run("BA*", env, S, G, lambda: _bidirectional(env, S, G, lambda e, n, t: n8(e, n), h_ba), _raw)


def improved_ba(env, S, G):
    return _run("Improved BA* [29]", env, S, G,
                lambda: _bidirectional(env, S, G, lambda e, n, t: n8(e, n), h_improved_ba), _raw)


def vns_ba(env, S, G, omega=0.5, eta=0.5, smoothing=True, rekey=False, pruning=True,
           neighbourhood="8-11-13", use_density=True, samples=15):
    """Keyword switches other than omega/eta exist only for the ablation study."""
    def post(path):
        pruned = prune(env, path) if pruning else path
        return pruned, (smooth(env, pruned, samples) if smoothing else pruned)
    neigh = n8_11_13 if neighbourhood == "8-11-13" else (lambda e, n, t: n8(e, n))
    return _run("VNS-BA*", env, S, G,
                lambda: _bidirectional(env, S, G, neigh, make_vns_heuristic(omega, eta, use_density), rekey), post)


ALGORITHMS = [astar, improved_astar, ba_star, improved_ba, vns_ba]
