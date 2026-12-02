import math
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from vnsba.env import Env
from vnsba.maps import MAPS, tuning_maps
from vnsba.planners import ALGORITHMS


def test_paths_valid():
    cases = [f() for f in MAPS.values()] + tuning_maps()
    for grid, S, G in cases:
        env = Env(grid)
        for fn in ALGORITHMS:
            r = fn(env, S, G)
            assert r.found, fn.__name__
            assert r.path[0] == S and r.path[-1] == G
            # every raw hop is collision free and every smoothed point lies on a free cell
            assert all(env.los(a, b) for a, b in zip(r.path, r.path[1:]))
            assert all(env.free(int(round(x)), int(round(y))) for x, y in r.curve)


def test_astar_not_longer_than_weighted():
    grid, S, G = MAPS["B"]()
    env = Env(grid)
    a, w = ALGORITHMS[0](env, S, G), ALGORITHMS[1](env, S, G)
    ln = lambda p: sum(math.dist(x, y) for x, y in zip(p, p[1:]))
    assert ln(a.path) <= ln(w.path) + 1e-9




def test_metrics_and_los():
    from vnsba.postprocess import turn_stats, prune
    # staircase of 7 diagonal-vs-straight turns of 45 deg each, as in the paper's A* rows (7 turns, 315 deg)
    poly = [(0, 0), (3, 0), (6, 3), (9, 3), (12, 6), (15, 6), (18, 9), (21, 9)]
    assert turn_stats(poly) == (6, 270.0)
    assert turn_stats([(0, 0), (1, 0), (2, 0), (3, 0)]) == (0, 0.0)   # collinear -> no turn
    import numpy as np
    wall = np.zeros((5, 5), dtype=np.uint8); wall[2, 1:4] = 1
    env = Env(wall)
    assert env.los((0, 0), (4, 0)) and not env.los((2, 0), (2, 4))
    assert abs(env.density((0, 0), (4, 4)) - 3 / 25) < 1e-12
    assert prune(env, [(0, 0), (1, 0), (2, 0), (3, 0)]) == [(0, 0), (3, 0)]


def test_digitised_maps():
    from vnsba.maps import tuning_maps, random_map, connected
    for g, s, t in list(f() for f in MAPS.values()) + tuning_maps():
        assert g[s[1], s[0]] == 0 and g[t[1], t[0]] == 0 and connected(g, s, t)
    assert [m()[0].shape for m in MAPS.values()] == [(20, 20), (40, 40), (60, 60), (80, 80)]
    a, b = random_map(20, .2, 3), random_map(20, .2, 3)
    assert (a[0] == b[0]).all()                                      # seeded -> reproducible


if __name__ == "__main__":
    test_paths_valid(); test_astar_not_longer_than_weighted(); test_metrics_and_los(); test_digitised_maps(); print("all ok")
