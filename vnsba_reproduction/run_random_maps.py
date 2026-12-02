"""Multi-seed study on random maps (our addition: the paper uses single maps, so it has no variance estimate).
    python run_random_maps.py
For each size x density x seed (seed = map id) all five planners run; we report mean +- std and a
paired Wilcoxon signed-rank test of VNS-BA* against each baseline.
Writes results/random_runs.csv, random_summary.csv, random_wilcoxon.csv, random_ablation.csv, random_summary.png"""
import collections
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import wilcoxon

from run_experiments import BASELINES, KEYS, algorithms
from vnsba.env import Env
from vnsba.maps import random_map
from vnsba.planners import vns_ba
from vnsba.runner import OUT, dump, evaluate, load_config

CFG = load_config()
RC = CFG["random_maps"]


def main():
    runs = []
    for n in RC["sizes"]:
        for dens in RC["densities"]:
            for seed in range(RC["seeds"]):
                grid, S, G = random_map(n, dens, seed)
                env = Env(grid)
                for fn in algorithms():
                    out = evaluate(fn, env, S, G, RC["timing_repetitions"])
                    if out:
                        runs.append(dict(size=n, density=dens, seed=seed, algorithm=out[0].name, **out[1]))
    dump("random_runs.csv", runs)

    groups = collections.defaultdict(list)
    for r in runs:
        groups[(r["size"], r["density"], r["algorithm"])].append(r)
    summary = []
    for (n, d, a), rs in groups.items():
        row = dict(size=n, density=d, algorithm=a, n_maps=len(rs))
        for k in KEYS + ["evals", "search_time", "generated"]:
            v = [x[k] for x in rs]
            row[k + "_mean"], row[k + "_std"] = round(np.mean(v), 4), round(np.std(v, ddof=1), 4)
        summary.append(row)
    dump("random_summary.csv", summary)

    # paired Wilcoxon per size (pooled over densities; pairs are the same map)
    idx = {(r["size"], r["density"], r["seed"], r["algorithm"]): r for r in runs}
    wil = []
    for n in RC["sizes"]:
        for base in BASELINES:
            for k in KEYS + ["search_time"]:
                v, b = [], []
                for d in RC["densities"]:
                    for s in range(RC["seeds"]):
                        x, y = idx.get((n, d, s, "VNS-BA*")), idx.get((n, d, s, base))
                        if x and y:
                            v.append(x[k]); b.append(y[k])
                v, b = np.array(v), np.array(b)
                diff = v - b
                p = wilcoxon(v, b).pvalue if np.any(diff != 0) else 1.0
                wil.append(dict(size=n, baseline=base, metric=k, n_pairs=len(v), vns_mean=round(v.mean(), 4),
                                baseline_mean=round(b.mean(), 4), vns_better_pct=round(100 * np.mean(diff < 0), 1),
                                p_value=float(f"{p:.3g}")))
    dump("random_wilcoxon.csv", wil)

    # ablation on random maps (60x60, density 0.2)
    variants = [("full VNS-BA*", {}), ("8-neighbourhood only", dict(neighbourhood="8")), ("no pruning", dict(pruning=False)),
                ("no spline smoothing", dict(smoothing=False)), ("no obstacle factor e^rho", dict(use_density=False)),
                ("omega=1, eta=0", dict(omega=1.0, eta=0.0)), ("omega=0, eta=1", dict(omega=0.0, eta=1.0))]
    abl = []
    for label, kw in variants:
        ms = []
        for seed in range(RC["seeds"]):
            grid, S, G = random_map(60, 0.2, seed)
            ms.append(evaluate(lambda e, a, b, kw=kw: vns_ba(e, a, b, **kw), Env(grid), S, G, RC["timing_repetitions"])[1])
        abl.append(dict(variant=label, **{k + "_mean": round(np.mean([m[k] for m in ms]), 3) for k in KEYS + ["evals", "search_time", "generated"]}))
    dump("random_ablation.csv", abl)

    # figure: mean turns / length / nodes vs map size at density 0.2
    fig, axs = plt.subplots(1, 4, figsize=(14, 3.2))
    for ax, (k, lab) in zip(axs, [("turns", "turns"), ("length", "path length"), ("nodes", "expanded nodes"), ("time", "time (s)")]):
        for algo in BASELINES + ["VNS-BA*"]:
            ys = [next(s for s in summary if s["size"] == n and s["density"] == 0.2 and s["algorithm"] == algo)[k + "_mean"] for n in RC["sizes"]]
            ax.plot(RC["sizes"], ys, "o-", label=algo, lw=2.2 if algo == "VNS-BA*" else 1)
        ax.set_xlabel("map size N (NxN)"); ax.set_ylabel(lab)
    axs[0].legend(fontsize=6)
    fig.suptitle(f"Random maps, 20% obstacles, mean over {RC['seeds']} maps", fontsize=10)
    fig.tight_layout(); fig.savefig(OUT / "random_summary.png", dpi=130)
    print("done")


if __name__ == "__main__":
    main()
