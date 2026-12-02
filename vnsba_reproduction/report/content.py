"""Single source of truth for the report. build_report.py renders it to LaTeX (IEEEtran) and Word.

Block types (tuples):
  ("h1", text) ("h2", text)           section / subsection
  ("p", text)                          paragraph (Unicode; renderers map symbols)
  ("bullets", [text, ...]) ("numbered", [text, ...])
  ("eq", tex, plain)                   numbered equation
  ("fig", file, caption, wide)         figure (path relative to project root); wide -> spans both columns
  ("table", caption, header, rows, wide)
  ("code", text)                       monospaced block
"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
R = ROOT / "results"


def rows(name):
    return list(csv.DictReader(open(R / name)))


res = {(r["map"], r["algorithm"]): r for r in rows("results.csv")}
comp = rows("comparison.csv")
ALGS = ["A*", "Improved A* [28]", "BA*", "Improved BA* [29]", "VNS-BA*"]
SHORT = {"A*": "A*", "Improved A* [28]": "Impr. A* [8]", "BA*": "BA*", "Improved BA* [29]": "Impr. BA* [9]", "VNS-BA*": "VNS-BA*"}


def g(x, nd=3):
    x = float(x)
    return f"{x:.{nd}f}".rstrip("0").rstrip(".") if nd else f"{x:.0f}"


def cmp_val(m, a, metric, key):
    r = next(r for r in comp if r["map"] == m and r["algorithm"] == a and r["metric"] == metric)
    return float(r[key])


# ---------- tables built from the result CSVs ----------
t_vns = []
for m in "ABCD":
    for metric, label in [("nodes", "Nodes (expanded)"), ("nodes (generated)", "Nodes (generated)"), ("turns", "Turns"),
                          ("angles", "Turn angles (deg)"), ("time", "Time"), ("length", "Path length")]:
        p, o = cmp_val(m, "VNS-BA*", metric, "published"), cmp_val(m, "VNS-BA*", metric, "ours")
        if metric == "time":
            row = [m, "Time (s | ms)", g(p) + " s", g(o * 1000, 2) + " ms", "n/a"]
        else:
            row = [m, label, g(p), g(o), f"{o - p:+.3f}".rstrip("0").rstrip(".")]
        t_vns.append(row)


def per_alg(metric, fmt=lambda v: g(v)):
    out = []
    for a in ALGS:
        out.append([SHORT[a]] + [f"{fmt(cmp_val(m, a, metric, 'published'))} / {fmt(cmp_val(m, a, metric, 'ours'))}" for m in "ABCD"])
    return out


t_nodes = []
for a in ALGS:
    t_nodes.append([SHORT[a]] + [f"{g(cmp_val(m, a, 'nodes', 'published'), 0)} / {res[(m, a)]['nodes']} / {res[(m, a)]['generated']}" for m in "ABCD"])
t_time = []
for a in ALGS:
    t_time.append([SHORT[a]] + [f"{g(cmp_val(m, a, 'time', 'published'))} s | {float(res[(m, a)]['time']) * 1000:.2f} / {float(res[(m, a)]['search_time']) * 1000:.2f} ms" for m in "ABCD"])

t6 = rows("table6_comparison.csv")
t_t6 = []
for a in ALGS[:-1]:
    r = [SHORT[a]]
    for metric in ["turns", "angles", "length", "nodes (generated)", "time"]:
        sel = [x for x in t6 if x["algorithm"] == a and x["metric"] == metric]
        r.append(f"{sum(float(x['published_pct']) for x in sel) / 4:.1f} / {sum(float(x['ours_pct']) for x in sel) / 4:.1f}")
    t_t6.append(r)

t_omega = [[r["omega"] + " / " + r["eta"], g(r["paper_nodes"]), g(r["avg_nodes"], 2), g(r["paper_length"], 2), g(r["avg_length"], 2),
            g(r["paper_time"], 2) + " s", f"{float(r['avg_time']) * 1000:.2f} ms"] for r in rows("omega_eta.csv")]

wil = rows("random_wilcoxon.csv")


def wv(size, base, metric, key):
    return next(r for r in wil if r["size"] == str(size) and r["baseline"] == base and r["metric"] == metric)[key]


t_rand = []
for n in (20, 40, 60, 80):
    for a in ALGS:
        base = a if a != "VNS-BA*" else "A*"
        key = "vns_mean" if a == "VNS-BA*" else "baseline_mean"
        row = [f"{n}x{n}", SHORT[a]]
        for metric, nd in [("turns", 1), ("angles", 0), ("length", 1), ("nodes", 1), ("search_time", 2)]:
            v = float(wv(n, base, metric, key))
            row.append(f"{v * 1000:.2f}" if metric == "search_time" else f"{v:.{nd}f}")
        t_rand.append(row)

t_sig = []
for n in (20, 40, 60, 80):
    for metric in ["turns", "angles", "nodes", "length"]:
        r = [f"{n}x{n}", metric]
        for b in ALGS[:-1]:
            p = float(wv(n, b, metric, "p_value"))
            r.append(f"{float(wv(n, b, metric, 'vns_better_pct')):.0f}%{'*' if p < 0.05 else ''}")
        t_sig.append(r)

abl = rows("ablation.csv")
rabl = rows("random_ablation.csv")
t_abl = []
for v in [x["variant"] for x in rabl]:
    row = [v]
    for metric in ["nodes", "turns", "length"]:
        vals = [float(x[metric]) for x in abl if x["variant"] == v]
        row.append(f"{sum(vals) / 4:.1f}")
    rr = next(x for x in rabl if x["variant"] == v)
    row += [f"{float(rr['nodes_mean']):.1f}", f"{float(rr['turns_mean']):.1f}", f"{float(rr['length_mean']):.1f}"]
    t_abl.append(row)

ENV = (R / "environment.txt").read_text().split("\n")
ver = {l.split()[0]: l.split()[1] for l in ENV if l and l.split()[0] in ("python", "numpy", "scipy", "matplotlib")}
hw = next(l.split(" ", 1)[1] for l in ENV if l.startswith("hardware"))
os_ = next(l.split(" ", 1)[1] for l in ENV if l.startswith("platform"))

# ---------- text ----------
TITLE = "Independent Re-Implementation and Reproduction Study of VNS-BA*: An Improved Bidirectional A* Path Planning Algorithm Based on Variable Neighborhood Search"
AUTHOR = "Muhammad Haseeb\nFAST National University of Computer and Emerging Sciences\nIslamabad, Pakistan"

ABSTRACT = (
    "This report presents an independent re-implementation and reproduction study of VNS-BA*, a global grid path-planning "
    "algorithm by Li, Li and Dai (Sensors, 2024) that combines an adaptive 8-11-13 variable neighbourhood, a bidirectional "
    "search whose two fronts attract each other through an obstacle-density-weighted heuristic, turn pruning, and local "
    "cubic-spline smoothing. No source code is published for the article, so the method was implemented from its text and "
    "equations in Python, together with the four comparison planners. Because the paper provides its test maps only as "
    "figures, the four benchmark maps and the four parameter-tuning maps were digitised from the PDF; our plain A* then "
    "reproduces the published A* path length exactly on three of four maps (28.627, 61.598, 59.385). On these maps VNS-BA* "
    "needs 3, 5, 4 and 12 turns (published: 4, 4, 4, 14), produces the shortest path on all four, and expands 6–18 times "
    "fewer nodes than A* (2–4 times fewer generated nodes). A paired Wilcoxon study on 240 additional random maps confirms significantly fewer turns and "
    "nodes (p < 0.001) at path lengths statistically equal to A*. Two published claims are not reproduced: the "
    "wall-clock speed-up (our VNS-BA* is slower in total time on small maps, largely because of spline fitting) and the "
    "strict superiority of ω = η = 0.5 beyond the paper's tuning maps. We also found that 6 of 80 entries in the paper's "
    "Table 6 do not follow from its own Tables 2–5. The overall verdict is (A) comparable for path-quality metrics and "
    "(C) lower for planning time."
)

BODY = []
add = BODY.append

# ---------------- I. Introduction
add(("h1", "Introduction"))
add(("p", "Global path planning [1] computes a collision-free route for a mobile robot from a start to a goal on a known map. "
          "On grid maps, A* [2] remains the workhorse because it is simple, complete and uses little memory, but it has well-known "
          "weaknesses: it expands many nodes in directions that do not lead to the goal, it produces paths with many small turns, "
          "and the resulting polyline is unsuitable for a robot with kinematic limits. Many variants address one weakness at a time. "
          "VNS-BA* [1] stacks five improvements in a single pipeline."))
add(("p", "Reproducing published algorithms is the only way to know which claims survive an independent reading of the text. "
          "This report documents such an attempt: we select one article without public source code, re-implement it, rebuild its "
          "experiments, compare our numbers with the published ones, and analyse every difference."))
add(("p", "This report makes five contributions. First, it provides a complete, independently written Python implementation of VNS-BA* "
          "and of the four planners it is compared with. Second, it provides digitised versions of the paper's four benchmark maps and four "
          "tuning maps, validated against the published A* path lengths. Third, it compares every metric with the published tables, including "
          "the paper's Table 1 (ω/η sweep) and Table 6 (improvement ratios). Fourth, it adds evidence the paper does not give: a study on 240 "
          "random maps with paired statistical tests, a component ablation, and a breakdown of search time versus post-processing time. Finally, "
          "it lists the information missing from the article and checks the internal consistency of its tables."))

# ---------------- II. Research problem and selected article
add(("h1", "Research Problem and Selected Article"))
add(("h2", "Selected article and eligibility"))
add(("p", "The selected article is P. Li, Y. Li and X. Dai, “VNS-BA*: An improved bidirectional A* path planning algorithm based on "
          "variable neighborhood search,” Sensors, vol. 24, no. 21, Art. 6929, 2024 [1]. Eligibility was checked as required: the article's "
          "Data Availability Statement reads “No new data were created or analyzed in this study”, no repository is cited, and a web search "
          "for the title and algorithm name returned only the journal pages. Two other candidate articles in the provided folder were rejected "
          "because their code is public (a Zenodo archive for the timetabling GA and a GitHub link for the lung-histopathology GA)."))
add(("h2", "Problem, objectives and contributions"))
add(("p", "Problem: traditional A* on grid maps traverses too many nodes, yields paths with many turns and large turning angles, and "
          "is slow on large, obstacle-rich maps. Objective: reduce redundant search, number of turns and total turning angle while keeping "
          "the path short. The article claims five contributions: (1) an adaptive 8-11-13 neighbourhood that expands extra nodes toward the "
          "target when the surroundings are free; (2) a bidirectional search in which each front aims at the current node of the opposite front; "
          "(3) a new heuristic that combines the distance to the opposite current node and to the opposite start with an obstacle-density factor; "
          "(4) removal of redundant path turns by line-of-sight pruning; and (5) cubic-spline smoothing applied only at the remaining turns."))
add(("h2", "Feasibility and reproducibility assessment"))
add(("p", "The method is grid-map bidirectional A* with the five components above (Section III). The article uses no dataset in the usual "
          "sense: its experiments run on four hand-designed grid maps (20×20 to 80×80) and four 20×20 tuning maps that are shown only as "
          "figures and are not released as files, so we recovered them by digitising the figures (Section IV). The paper used MATLAB 2018b, "
          "whereas our implementation needs only Python 3 with NumPy, SciPy and Matplotlib on a CPU; the paper-map experiments take about "
          "10 seconds and the 240-map study about 25 seconds on a laptop CPU. Practical feasibility is therefore high: the algorithm is a "
          "small extension of A*, the maps are small, and no training or GPU is involved."))
add(("p", "The level of detail is only partly sufficient. Equations (1)–(11) and the pruning and smoothing procedures are specified well "
          "enough to implement, but the exact weights and coordinates of the benchmark are not. Eight points are missing or unclear: "
          "(i) the five extra cells of the 13-neighbourhood; (ii) the start and goal coordinates, which can be recovered from the figures; "
          "(iii) the definitions of “number of nodes” and “turns”, including whether turns are counted before or after smoothing; "
          "(iv) whether heuristic keys are re-evaluated when the opposite front moves; (v) the termination or meeting rule; "
          "(vi) the implementation of baselines [8] and [9]; (vii) the hardware and the exact timing protocol, where times of 4–300 s on "
          "tiny grids suggest an unoptimised implementation; and (viii) the control-point spacing of the spline."))

# ---------------- III. Methodology
add(("h1", "Methodology"))
add(("h2", "Original methodology (as published)"))
add(("p", "A grid cell is free (0) or an obstacle (1). A* expands the open node with the smallest f(n) = g(n) + h(n), where g is the travelled "
          "cost and h a heuristic. The paper switches h between Euclidean and Manhattan distance according to whether the straight line to the "
          "target is obstacle-free (Section 2 of [1])."))
add(("eq", "f(n) = g(n) + h(n)", "f(n) = g(n) + h(n)"))
add(("p", "Adaptive 8-11-13 neighbourhood (a variable-neighbourhood idea in the sense of [6]). Node n first looks at its eight neighbours. If any of them is an obstacle, only the 8-neighbourhood is "
          "used. Otherwise, with v the vector from n to the target: if v is parallel to an axis, three extra nodes in that direction are added (11 "
          "neighbours); if v lies in a quadrant, five extra nodes toward that quadrant are added (13 neighbours) (Fig. 1)."))
add(("fig", "results/figures/neighbourhoods.png", "Adaptive neighbourhoods: (a) 8, (b) 13 with our choice of the five extra cells (assumption A2), (c) 11.", False))
add(("p", "Bidirectional search [3]. A forward search from the start S and a backward search from the goal G are expanded alternately. Each front uses "
          "the current node of the other front as its target, a scheme introduced in [7] and refined in [1]. For a node n of one front, with “opp” the other front, the heuristic is"))
add(("eq", "p(n) = \\omega\\, d(n,\\mathrm{opp\\_cur}) + \\eta\\, d(n,\\mathrm{opp\\_start})", "p(n) = ω·d(n, opp_cur) + η·d(n, opp_start)"))
add(("eq", "h(n) = e^{\\rho}\\, p(n)", "h(n) = e^ρ · p(n)"))
add(("eq", "g(n) = \\sum_{i=1}^{n}\\sqrt{(x_i-x_{i-1})^2+(y_i-y_{i-1})^2}", "g(n) = Σ √((xᵢ − xᵢ₋₁)² + (yᵢ − yᵢ₋₁)²)"))
add(("p", "where ρ is the obstacle density inside the rectangle spanned by n and the opposite current node, d is the Euclidean/Manhattan switch, "
          "and ω = η = 0.5 were chosen by a sweep (Table 1 of [1]). Pruning keeps an anchor and walks along the path while the straight segment "
          "anchor→node is obstacle-free; the last reachable node becomes the next anchor. Smoothing selects four control points P1..P4 on the "
          "two legs around each remaining turn (not the turn vertex itself), fits a cubic spline [5] through them with continuous first and second "
          "derivatives (Eqs. (8)–(11) of [1]), and keeps straight sections untouched."))
add(("fig", "results/figures/pipeline.png", "VNS-BA* pipeline implemented in this work; d₁ and d₂ are the distances to the opposite front's current node and start node (draw.io source: results/figures/pipeline.drawio).", False))
add(("h2", "Independent implementation versus original"))
add(("p", "Table {tab:orig} compares each component of the published method with our implementation. Where the article leaves a choice open, "
          "we made the simplest choice consistent with its text and list it as an assumption in Section V."))
add(("table", "Original methodology, our implementation, and modifications", ["Component", "Original paper", "Our implementation / modification"], [
    ["8-11-13 neighbourhood", "Extra 3 (axis) or 5 (quadrant) nodes; cells not listed", "Axis: cells 2, 3, 4 steps along the axis; quadrant: 5 outer-ring cells of the 5×5 block facing the target (A2)"],
    ["Bidirectional rule", "Target = opposite current node; meeting “in the middle”", "Alternating expansion; stop when a node is already known to the other front (A6)"],
    ["Heuristic", "Eqs. (5)–(7), ω = η = 0.5", "Same equations; keys fixed when a node is pushed to the heap (A5)"],
    ["Pruning", "Greedy line-of-sight (Sec. 3.3)", "Same; Bresenham line of sight [4]"],
    ["Smoothing", "Cubic spline at turns, P1..P4", "scipy CubicSpline through P1..P4, spacing d = min(1.5, ¼·shorter leg); rejected if it touches an obstacle"],
    ["Baselines [8], [9]", "Re-implemented by the authors, not specified", "Stand-ins: weighted A* (w = 1.5) and alternating BA* with e^ρ-weighted heuristic (A3, A4)"],
    ["Maps", "Figures only", "Digitised from the PDF (A1)"],
    ["Language / timing", "MATLAB 2018b, seconds", "Python, milliseconds, median of 10 runs (A8)"],
], True, "orig"))

# ---------------- IV. Dataset
add(("h1", "Dataset and Preprocessing"))
add(("p", "The article uses no external dataset; its data are the grid maps drawn in Figs. 3 and 8–11. They are not distributed as files. "
          "We therefore digitised them from the PDF with a script (tools/digitize_maps.py): each figure panel is rendered at 500 dpi, the axes "
          "frame is located, the frame is divided into N×N cells, a cell is marked as an obstacle when more than half of its inner area has the "
          "obstacle grey level, and the start (red) and goal (green) markers are read from their centroids. The paper's plots run from 1 to N+1, i.e. "
          "N cells per side."))
add(("fig", "results/figures/digitisation_check.png", "Digitisation check: paper figure panels (top) versus digitised maps used here (bottom). Paper figures reproduced under CC BY 4.0 from [1].", True))
add(("p", "Validation: running plain A* on the digitised maps gives path lengths 28.627, 61.598, 59.385 and 102.125, versus published 28.627, 61.598, 59.385 and "
          "103.297. Exact agreement on three maps is strong evidence that the maps and the 8-connected, corner-touching-allowed grid model are the same as the paper's. "
          "Residual risk: isolated cells under the path overlay or small markers may be misread; this affects at most a few cells per map."))
add(("table", "Maps used", ["Map (source)", "Size", "Obstacle %", "Start → goal"], [
    ["A (Fig. 8)", "20×20", "19.5", "(19,0) → (0,19)"], ["B (Fig. 9)", "40×40", "26.3", "(39,39) → (0,0)"],
    ["C (Fig. 10)", "60×60", "24.9", "(3,17) → (55,32)"], ["D (Fig. 11)", "80×80", "34.3", "(9,75) → (75,9)"],
    ["T1–T4 (Fig. 3)", "20×20", "17.2/16.0/19.5/20.0", "as in paper"],
    ["Random (ours)", "20–80", "10/20/30", "opposite corners"],
], False, "maps"))
add(("p", "Data split: there is no train/validation/test split because the method has no learned parameters. The only tuned parameters, ω and η, are chosen on the four tuning maps T1–T4, which are disjoint from the evaluation maps A–D, as in the paper. "
          "Preprocessing: the binary occupancy grid is stored as a list of lists for fast access, and an integral image (summed-area table) is "
          "built so that the obstacle density ρ of any rectangle costs four look-ups. Start and goal cells are forced free. As in the paper, diagonal "
          "moves that touch an obstacle corner are allowed because the cell size already contains the safety margin. For the multi-seed study we "
          "added random maps (sizes 20, 40, 60, 80; densities 10, 20, 30 %; seeds 0–19), re-drawn deterministically until start and goal are connected."))

# ---------------- V. Implementation
add(("h1", "Implementation"))
add(("p", f"The code is written from the paper's text; no third-party planning code was consulted. Python {ver['python']}, NumPy {ver['numpy']}, SciPy {ver['scipy']} "
          f"(CubicSpline only) [10] and Matplotlib {ver['matplotlib']} [12] are the only dependencies (NumPy [11]). The project layout is: vnsba/env.py (grid, Bresenham line of sight, density, "
          "distance switch), vnsba/planners.py (all five planners), vnsba/postprocess.py (pruning, smoothing, metrics), vnsba/maps.py, run_experiments.py, "
          "run_random_maps.py, config.json (all parameters), tests/ and the README with run instructions."))
add(("p", "All planners share one engine so that timing differences stem from the algorithms: a binary heap whose f-values are fixed when a node is pushed, with lazy deletion. "
          "The bidirectional engine is summarised below."))
add(("code",
     "BIDIRECTIONAL(S, G, neighbours, h):\n"
     "  F <- Side(S); B <- Side(G); turn <- F\n"
     "  while some open list is non-empty:\n"
     "    side, other <- turn, opposite(turn)\n"
     "    flip turn\n"
     "    n <- pop min-f node of side.open\n"
     "    side.closed += n; side.cur <- n\n"
     "    if n known to other: meet <- n; stop\n"
     "    for (m, cost) in neighbours(n, other.cur):\n"
     "      if g(n)+cost < g(m):\n"
     "        g(m) <- g(n)+cost; parent(m) <- n\n"
     "        push m, f = g(m)+h(m, other.cur,\n"
     "                           other.start)\n"
     "      if m known to other: meet <- m; stop\n"
     "  return chain(F, meet) +\n"
     "         reverse(chain(B, meet))"))
add(("p", "Metrics. Expanded nodes = nodes moved to a closed list (both fronts); generated nodes = distinct nodes ever placed in an open list. "
          "Because the paper does not define “number of nodes”, both are reported. Turns and turn angles are counted on the final polyline after "
          "dropping collinear points: a turn is any heading change, and the angle metric is the sum of absolute heading changes in degrees "
          "(for the baselines this reproduces the paper's pattern, e.g. 7 turns of 45° = 315°). For VNS-BA* they are measured on the pruned polyline "
          "before spline fitting (the paper's 208.967° for 4 turns is not a multiple of 45°, which implies this). Path length is measured on the "
          "smoothed curve. Time is the median of 10 runs and is reported both as search-only and as total (search + pruning + smoothing)."))
add(("table", "Assumptions and deviations (all documented in README)", ["ID", "Assumption / deviation", "Reason"], [
    ["A1", "Maps digitised from figures", "No map files published"],
    ["A2", "13-neighbourhood = 5 outer-ring cells facing the target quadrant", "Cells not specified"],
    ["A3", "Improved A* [8] ≈ weighted A*, w = 1.5", "Paper [8] not provided; behaviour in [1] (longer detours) is consistent"],
    ["A4", "Improved BA* [9] = alternating BA*, 8-neighbourhood, h = e^ρ·d(n, opp_cur)", "Description in [1] only"],
    ["A5", "Heuristic keys fixed at insertion (re-keying studied as ablation)", "Standard heap A*; paper silent"],
    ["A6", "Meeting rule: node known to the other front", "Paper: “meet in the middle”"],
    ["A7", "Metric definitions as in Section V", "Paper does not define them"],
    ["A8", "Python, ms timing, median of 10 runs", "Paper: MATLAB 2018b, seconds, protocol unknown"],
    ["A9", "Spline spacing d = min(1.5, ¼·shorter leg), 15 samples", "Spacing not given"],
], False, "assump"))

# ---------------- VI. Experimental setup
add(("h1", "Experimental Setup"))
add(("p", f"All experiments ran on {hw} ({os_}) using the CPU only, with Python {ver['python']}, NumPy {ver['numpy']}, SciPy {ver['scipy']} "
          f"and Matplotlib {ver['matplotlib']}; the exact versions are recorded in results/environment.txt. Four experiments were carried out. "
          "The first reproduces Tables 2–6 of the paper by running the five planners on the four digitised maps A–D with ω = η = 0.5 and an "
          "Improved A* weight of 1.5. The second reproduces Table 1 by varying ω from 0 to 1 in steps of 0.1 (η = 1 − ω) and averaging over "
          "the four digitised tuning maps. The third repeats the comparison on 240 random maps (4 sizes × 3 densities × 20 seeds) and tests "
          "VNS-BA* against each baseline with a paired two-sided Wilcoxon signed-rank test [13]. The fourth is an ablation that removes one "
          "VNS-BA* component at a time: the variable neighbourhood (8-neighbourhood only), pruning, spline smoothing, the e^ρ factor, the "
          "balance of ω and η (both extremes), and fixed heap keys (open list re-keyed on every pop)."))
add(("p", "All planners are deterministic, so repeated runs only average out timing noise; we report the median of 10 runs on the paper's "
          "maps and of 3 runs on the random maps. The only seeded component is random-map generation (seeds 0–19)."))

# ---------------- VII. Results
add(("h1", "Results and Comparison"))
add(("h2", "Reproduction on the paper's maps"))
add(("p", "Table {tab:vns} compares the published and reproduced results for VNS-BA*. Tables {tab:turns}–{tab:time} give the other planners."))
add(("table", "VNS-BA*: published versus our result (difference = ours − published)", ["Map", "Metric", "Published", "Our result", "Difference"], t_vns, False, "vns"))
add(("table", "Number of turns, published / ours", ["Planner", "Map A", "Map B", "Map C", "Map D"], per_alg("turns", lambda v: g(v, 0)), True, "turns"))
add(("table", "Path length, published / ours", ["Planner", "Map A", "Map B", "Map C", "Map D"], per_alg("length"), True, "length"))
add(("table", "Nodes: published / our expanded / our generated", ["Planner", "Map A", "Map B", "Map C", "Map D"], t_nodes, True, "nodes"))
add(("table", "Time: published (s, MATLAB) | ours total / search-only (ms, Python)", ["Planner", "Map A", "Map B", "Map C", "Map D"], t_time, True, "time"))
for m in "ABCD":
    pass
add(("figs", ["results/map_A.png", "results/map_B.png", "results/map_C.png", "results/map_D.png"],
     "Paths of the five planners on the digitised maps A (20×20), B (40×40), C (60×60) and D (80×80), top to bottom; red circle = start, green square = goal.", True))
add(("p", "Improvement ratios as defined in the paper, (other − VNS-BA*)/other, averaged over the four maps are in Table {tab:t6} (published / ours)."))
add(("table", "Average improvement of VNS-BA* over each baseline, % (published / ours)", ["Baseline", "Turns", "Angles", "Length", "Nodes (gen.)", "Time"], t_t6, True, "t6"))
add(("h2", "Weight sweep (paper Table 1)"))
add(("p", "Table {tab:omega} and the corresponding figure repeat the paper's ω/η sweep on the digitised tuning maps. As in the paper, the "
          "number of nodes is lowest at ω = η = 0.5 (19.0 on average, against 22.5 at ω = 0 and 25.75 at ω = 1). Path length is almost flat "
          "across the sweep (22.65–23.40), so the choice of weights mainly affects search effort, not path quality."))
add(("table", "ω/η sweep on the digitised tuning maps (published / ours)", ["ω / η", "Nodes pub", "Nodes ours", "Length pub", "Length ours", "Time pub", "Time ours"], t_omega, True, "omega"))
add(("fig", "results/omega_eta.png", "ω/η sweep: ours versus published Table 1.", True))
add(("h2", "Multiple runs on random maps"))
add(("p", "Table {tab:rand} reports means pooled over the three densities (60 maps per size); Table {tab:sig} the share of maps on which VNS-BA* is strictly better than each baseline "
          "(order: A*, Impr. A*, BA*, Impr. BA*), an asterisk marking a significant paired Wilcoxon difference (p < 0.05)."))
add(("table", "Random maps: means over 60 maps per size (time = search only, ms)", ["Size", "Planner", "Turns", "Angles", "Length", "Nodes (exp.)", "Search ms"], t_rand, True, "rand"))
add(("table", "Share of maps where VNS-BA* is better (* = p < 0.05)", ["Size", "Metric", "vs A*", "vs Impr. A*", "vs BA*", "vs Impr. BA*"], t_sig, False, "sig"))
add(("fig", "results/random_summary.png", "Random maps, 20 % obstacles, means over 20 maps.", True))
add(("h2", "Ablation"))
add(("p", "Table {tab:abl} removes one component of VNS-BA* at a time. Without the variable neighbourhood the planner expands 40 % more nodes "
          "on maps A–D (60.0 versus 42.8), and without pruning the number of turns almost triples (17.0 versus 6.0). Removing spline smoothing "
          "or the obstacle factor changes the results only slightly. Section VIII-D discusses these effects."))
add(("table", "Ablation: mean over maps A–D | random 60×60, 20 % (20 maps)", ["Variant", "Nodes A–D", "Turns A–D", "Length A–D", "Nodes rnd", "Turns rnd", "Length rnd"], t_abl, True, "abl"))

# ---------------- VIII. Critical analysis
add(("h1", "Critical Analysis and Discussion"))
add(("h2", "Verdict"))
add(("p", "Table {tab:verdict} sets each claim of the article against our evidence and grades it as comparable (A), improved (B) or lower (C)."))
add(("table", "Claim-by-claim verdict (A = comparable, B = improved, C = lower)", ["Published claim", "Our evidence", "Verdict"], [
    ["Far fewer turns", "3/5/4/12 vs 4/4/4/14; −60 % vs A* on average; significant on all random sizes", "A"],
    ["Smaller total turn angle", "Lower on 3 of 4 maps vs published value; 70–77 % below baselines on average", "A (B in magnitude)"],
    ["Shortest or equal path", "Shortest on A–D; equal to A*/BA* on random maps (p ≥ 0.099), shorter than the improved variants (p < 0.02)", "A"],
    ["Fewer expanded nodes on large maps", "Fewest expanded nodes everywhere; generated nodes 82–350 vs paper 100–355 (same scale)", "A"],
    ["Faster planning time", "Search-only time is below A* on all four maps (roughly 15 %, 58 %, 15 % and 72 % faster; timings vary by about 1 point between runs); total time (with spline fitting) is slower than A* on A and C and slower than both improved variants on every map", "C"],
    ["ω = η = 0.5 is optimal", "Minimum nodes and length at ω = 0.5 on digitised tuning maps; on random maps ω = 1 is marginally better", "A (tuning maps), not general"],
], True, "verdict"))
add(("p", "Overall: (A) comparable for path-quality claims; (C) lower for planning time. A higher or lower number alone is not treated as improvement or failure; "
          "each difference is explained below."))
add(("h2", "Sources of difference"))
add(("p", "The first source of difference is the data. Our maps are digitised rather than the authors' files, and start and goal are taken "
          "from marker centroids. The exact agreement of A* path lengths on maps A, B and C shows that the maps are faithful, although a few "
          "cells may differ. The residual difference on map D (102.125 versus 103.297) is notable: 102.125 also appears as the published BA* "
          "length on D, so it is probably the optimal 8-connected length, and the published A* value is slightly suboptimal because heuristic "
          "switching makes h inadmissible."))
add(("p", "The second source is settings and parameters. We used ω = η = 0.5 as published, but the 13-neighbourhood cells, the spline "
          "spacing and the internals of the baselines had to be assumed (A2–A4, A9). The baselines are the weakest link. For example, our "
          "Improved A* is a greedy weighted A*, so on some maps it is faster and shorter than the published “Improved A*”, which makes the "
          "size of the VNS-BA* gains over it incomparable (Table {tab:t6})."))
add(("p", "Randomness plays only a small role. Everything is deterministic, so only timing varies between repetitions. Tie-breaking in "
          "the open list is, however, a hidden source of difference: our A* has 18 turns on map C against 7 published, for a path of equal "
          "length. The random-map study quantifies map-to-map variation, which the paper does not."))
add(("p", "Software, hardware and units also differ. MATLAB seconds and Python milliseconds cannot be compared directly. The published "
          "times of 4–300 s for grids of at most 80×80 point to list-scanning implementations, whereas ours uses a heap. The ablation shows "
          "how sensitive time is to this choice: re-scoring the open list on every pop makes VNS-BA* 3–75 times slower."))
add(("p", "Missing details are the last source. “Number of nodes” is not defined in the paper. Our generated-node counts for VNS-BA* "
          "(82, 183, 226, 350) are close to the published 100, 252, 257 and 355, while our expanded counts (17–72) are far lower, so the "
          "paper most likely counts visited cells, i.e. the coloured cells in its figures. To fill such gaps we introduced four deviations: "
          "stand-in baselines, fixed heap keys, a stop rule based on shared nodes, and separate measurement of search and post-processing time."))
add(("h2", "Why planning time is not reproduced"))
add(("p", "The extra work per expansion in VNS-BA* is real: up to 13 neighbours, and every heuristic call performs two Bresenham line-of-sight scans and one "
          "integral-image lookup. Post-processing adds a spline fit per turn; of the roughly 4 ms total on random 60×60 maps (20 % obstacles), only about 1.3 ms is search. "
          "Search-only time shows the trend the paper describes: the advantage over A* grows with map size (A: 0.41 vs 0.48 ms, D: 1.83 vs 6.51 ms) and VNS-BA* "
          "overtakes plain BA* on the 80×80 random maps (about 1.9 vs 2.3 ms search time, p < 0.02). Against the improved baselines the claim fails, but those are our stand-ins and are "
          "greedy by construction, so this comparison should not be over-interpreted."))
add(("h2", "Where the gains come from"))
add(("p", "The ablation attributes the turn reduction mainly to pruning (turns 3→11, 5→18, 4→13, 12→26 on A–D without it; 14.9→26.3 on random maps) and the node reduction "
          "to the 8-11-13 neighbourhood (expanded nodes +12 % to +55 % without it). The e^ρ factor has a small effect (≈ +1–2 % nodes, +2 % length on random maps), "
          "and ω/η matter moderately (η-only, ω = 0, costs +15 % nodes on random maps; ω-only is 4 % better), consistent with the shallow curve of the paper's Table 1."))
add(("h2", "Internal consistency of the article"))
add(("p", "Recomputing Table 6 from Tables 2–5 (tools/check_paper_table6.py) shows that 6 of the 80 printed entries differ by more than 0.1 percentage points, e.g. "
          "Improved A*, map D, nodes: printed +3.20 %, recomputed −3.20 % (sign), and BA*, map D, angles: printed 50.15 %, recomputed 37.69 %. "
          "These look like transcription errors and do not alter the conclusions, but they illustrate why independent recomputation is valuable."))

# ---------------- IX. Limitations
add(("h1", "Limitations"))
add(("p", "This study has several limitations. The maps are digitised and the two comparison algorithms [8], [9] are approximations, so "
          "absolute numbers cannot match the paper and only trends are comparable. Timing in Python on one machine cannot be compared with "
          "the published MATLAB timings, and on grids this small it is dominated by implementation constants. Only static, known, 8-connected "
          "grids are studied; the kinematic feasibility of the smoothed path was not tested on a robot, and the smoothing check is cell-based. "
          "The random-map study uses a single obstacle model with independent cells, which is easier than the structured maps of the paper. "
          "Finally, some design choices (A2, A5, A6, A9) could influence the results, and the ablation covers A5 but not every alternative."))

# ---------------- X. Conclusion
add(("h1", "Conclusion"))
add(("p", "VNS-BA* was re-implemented independently from the article. On digitised copies of the paper's maps it reproduces the central quality claims: far fewer turns "
          "(3/5/4/12 versus 4/4/4/14 published), smaller turning angles, shortest paths on all four maps and 6–18 times fewer expanded nodes than A*; "
          "the exact match of our A* path lengths with the published ones on three maps supports the fidelity of the setup. A 240-map statistical study confirms the "
          "turn and node reductions with p < 0.001 at equal path length. The published speed-up and the generality of ω = η = 0.5 are only partially reproduced: search time "
          "improves over A* as maps grow, but total time in Python is higher because of spline fitting and the heavier heuristic. Missing definitions in the article "
          "(node count, 13-neighbourhood cells, baseline details) and six inconsistent entries in its Table 6 limit exact reproducibility, so we rate the study (A) comparable "
          "for path quality and (C) lower for planning time."))

REFS = [
    "P. Li, Y. Li, and X. Dai, “VNS-BA*: An improved bidirectional A* path planning algorithm based on variable neighborhood search,” Sensors, vol. 24, no. 21, Art. no. 6929, Oct. 2024, doi: 10.3390/s24216929.",
    "P. E. Hart, N. J. Nilsson, and B. Raphael, “A formal basis for the heuristic determination of minimum cost paths,” IEEE Trans. Syst. Sci. Cybern., vol. SSC-4, no. 2, pp. 100–107, Jul. 1968.",
    "I. Pohl, “Bidirectional search,” in Machine Intelligence 6, B. Meltzer and D. Michie, Eds. Edinburgh, U.K.: Edinburgh Univ. Press, 1971, pp. 127–140.",
    "J. E. Bresenham, “Algorithm for computer control of a digital plotter,” IBM Syst. J., vol. 4, no. 1, pp. 25–30, 1965.",
    "C. de Boor, A Practical Guide to Splines. New York, NY, USA: Springer-Verlag, 1978.",
    "N. Mladenović and P. Hansen, “Variable neighborhood search,” Comput. Oper. Res., vol. 24, no. 11, pp. 1097–1100, 1997.",
    "C. Li, X. Huang, J. Ding, K. Song, and S. Lu, “Global path planning based on a bidirectional alternating search A* algorithm for mobile robots,” Comput. Ind. Eng., vol. 168, Art. no. 108123, 2022.",
    "Y. Liu, C. Wang, H. Wu, and Y. Wei, “Mobile robot path planning based on kinematically constrained A-star algorithm and DWA fusion algorithm,” Mathematics, vol. 11, no. 21, Art. no. 4552, 2023.",
    "H. Zhang, Y. Tao, and W. Zhu, “Global path planning of unmanned surface vehicle based on improved A-star algorithm,” Sensors, vol. 23, no. 14, Art. no. 6647, 2023.",
    "P. Virtanen et al., “SciPy 1.0: Fundamental algorithms for scientific computing in Python,” Nature Methods, vol. 17, pp. 261–272, 2020.",
    "C. R. Harris et al., “Array programming with NumPy,” Nature, vol. 585, pp. 357–362, 2020.",
    "J. D. Hunter, “Matplotlib: A 2D graphics environment,” Comput. Sci. Eng., vol. 9, no. 3, pp. 90–95, 2007.",
    "F. Wilcoxon, “Individual comparisons by ranking methods,” Biometrics Bulletin, vol. 1, no. 6, pp. 80–83, 1945.",
]
