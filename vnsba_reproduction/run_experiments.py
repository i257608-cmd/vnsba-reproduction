"""Reproduce the paper's experiments on its (digitised) maps.   python run_experiments.py
Writes to results/: results.csv, comparison.csv, table6.csv, table6_comparison.csv,
omega_eta.csv/.png, ablation.csv, map_A..D.png, environment.txt"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from vnsba.env import Env
from vnsba.maps import MAPS, tuning_maps
from vnsba.paper_results import PAPER, TABLE1
from vnsba.planners import ALGORITHMS, improved_astar, vns_ba
from vnsba.postprocess import length
from vnsba.runner import OUT, dump, evaluate, load_config, write_environment

CFG = load_config()
BASELINES = ["A*", "Improved A* [28]", "BA*", "Improved BA* [29]"]
KEYS = ["nodes", "turns", "angles", "time", "length"]


def algorithms():
    """Planners with parameters taken from config.json."""
    return [
        lambda e, s, g: ALGORITHMS[0](e, s, g),
        lambda e, s, g: improved_astar(e, s, g, CFG["improved_astar_weight"]),
        lambda e, s, g: ALGORITHMS[2](e, s, g),
        lambda e, s, g: ALGORITHMS[3](e, s, g),
        lambda e, s, g: vns_ba(e, s, g, CFG["omega"], CFG["eta"], samples=CFG["spline_samples"]),
    ]


def draw(env, S, G, results, title, fname):
    fig, axs = plt.subplots(1, len(results), figsize=(3.2 * len(results), 3.4))
    for ax, r in zip(axs, results):
        ax.imshow(env.grid, cmap="Greys", origin="lower")
        ax.plot(*zip(*r.curve), "r-", lw=1.4)
        ax.plot(*S, "ro", mfc="none"); ax.plot(*G, "gs")
        ax.set_title(r.name, fontsize=8); ax.set_xticks([]); ax.set_yticks([])
    fig.suptitle(title, fontsize=10)
    fig.tight_layout(); fig.savefig(OUT / fname, dpi=130); plt.close(fig)


def ratio(other, vns):
    return round(100 * (other - vns) / other, 2)


def main():
    reps = CFG["timing_repetitions"]
    rows, comp, store = [], [], {}
    for mk, mf in MAPS.items():
        grid, S, G = mf()
        env = Env(grid)
        res = []
        for fn in algorithms():
            out = evaluate(fn, env, S, G, reps)
            assert out, f"planner failed on map {mk}"
            r, m = out
            res.append(r); store[(mk, r.name)] = m
            rows.append(dict(map=mk, size=f"{grid.shape[0]}x{grid.shape[1]}", algorithm=r.name, **m))
            for name, pub in zip(KEYS, PAPER[mk][r.name]):
                comp.append(dict(map=mk, algorithm=r.name, metric=name, published=pub, ours=m[name],
                                 diff=round(m[name] - pub, 3)))
            # the paper does not define "number of nodes": also compare against our generated-node count
            comp.append(dict(map=mk, algorithm=r.name, metric="nodes (generated)", published=PAPER[mk][r.name][0],
                             ours=m["generated"], diff=m["generated"] - PAPER[mk][r.name][0]))
        draw(env, S, G, res, f"Map {mk} ({grid.shape[0]}x{grid.shape[1]})", f"map_{mk}.png")
    dump("results.csv", rows)
    dump("comparison.csv", comp)

    # Table 6 (improvement ratio of VNS-BA* over each baseline): ours and the one implied by the paper
    t6, t6c = [], []
    for algo in BASELINES:
        for mk in MAPS:
            v, o = store[(mk, "VNS-BA*")], store[(mk, algo)]
            t6.append(dict(algorithm=algo, map=mk, **{k: ratio(o[k], v[k]) for k in KEYS}))
            pv, po = PAPER[mk]["VNS-BA*"], PAPER[mk][algo]
            for i, k in enumerate(KEYS):
                t6c.append(dict(algorithm=algo, map=mk, metric=k, published_pct=ratio(po[i], pv[i]),
                                ours_pct=ratio(o[k], v[k])))
            t6c.append(dict(algorithm=algo, map=mk, metric="nodes (generated)", published_pct=ratio(po[0], pv[0]),
                            ours_pct=ratio(o["generated"], v["generated"])))
    dump("table6.csv", t6)
    dump("table6_comparison.csv", t6c)

    # Table 1: omega/eta sweep (eta = 1 - omega), mean over the 4 tuning maps (digitised Fig. 3)
    sweep, tm = [], [(Env(g), s, t) for g, s, t in tuning_maps()]
    step = CFG["tuning_sweep_step"]
    for i in range(round(1 / step) + 1):
        w = round(i * step, 2)
        rs = [evaluate(lambda e, a, b: vns_ba(e, a, b, omega=w, eta=round(1 - w, 2)), env, S, G, reps)[1]
              for env, S, G in tm]
        sweep.append(dict(omega=w, eta=round(1 - w, 2),
                          avg_nodes=np.mean([r["nodes"] for r in rs]), avg_time=np.mean([r["time"] for r in rs]),
                          avg_length=round(np.mean([r["length"] for r in rs]), 3),
                          paper_nodes=TABLE1[w][0], paper_time=TABLE1[w][1], paper_length=TABLE1[w][2]))
    dump("omega_eta.csv", sweep)
    fig, ax = plt.subplots(1, 3, figsize=(11, 3))
    ws = [s["omega"] for s in sweep]
    for a, (mine, pub, lab) in zip(ax, [("avg_nodes", "paper_nodes", "avg nodes"), ("avg_time", "paper_time", "avg time (s)"),
                                        ("avg_length", "paper_length", "avg length")]):
        a.plot(ws, [s[mine] for s in sweep], "o-", label="ours")
        a2 = a.twinx() if mine == "avg_time" else a
        a2.plot(ws, [s[pub] for s in sweep], "s--", c="C1", label="paper")
        a.set_ylabel(lab); a.set_xlabel("omega (eta = 1-omega)"); a.legend(loc="best", fontsize=7)
    fig.tight_layout(); fig.savefig(OUT / "omega_eta.png", dpi=130); plt.close(fig)

    # Ablation (not in paper): switch off one VNS-BA* component at a time
    variants = [("full VNS-BA*", {}), ("8-neighbourhood only", dict(neighbourhood="8")),
                ("no pruning", dict(pruning=False)), ("no spline smoothing", dict(smoothing=False)),
                ("no obstacle factor e^rho", dict(use_density=False)),
                ("omega=1, eta=0", dict(omega=1.0, eta=0.0)), ("omega=0, eta=1", dict(omega=0.0, eta=1.0)),
                ("re-keyed open list", dict(rekey=True))]
    abl = []
    for mk, mf in MAPS.items():
        grid, S, G = mf(); env = Env(grid)
        for label, kw in variants:
            _, m = evaluate(lambda e, a, b, kw=kw: vns_ba(e, a, b, **kw), env, S, G, reps)
            abl.append(dict(map=mk, variant=label, **m))
    dump("ablation.csv", abl)
    write_environment()
    print(f"done -> {OUT}")


if __name__ == "__main__":
    main()
