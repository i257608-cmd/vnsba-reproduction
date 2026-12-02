# Research paper analysis and feasibility (assignment section 3)

Article: P. Li, Y. Li, X. Dai, "VNS-BA*: An Improved Bidirectional A* Path Planning Algorithm Based on Variable Neighborhood Search",
Sensors 2024, 24(21), 6929, doi:10.3390/s24216929.

**Eligibility.** No source code published (Data Availability Statement says no data/code; no repository cited; web search found none).
Other folder papers rejected: peerj-cs-1200 (code on Zenodo), s41598-025-86362-8 (GitHub).

1. **Problem, objectives, contributions.** A* on grids expands too many nodes, makes many turns/large turning angles, is slow on big maps.
   Objective: fewer nodes/turns/angles and less time at equal path length. Contributions: (i) adaptive 8-11-13 neighbourhood,
   (ii) bidirectional search with each front targeting the other's current node, (iii) heuristic h = e^rho (w d(n, opp_cur) + eta d(n, opp_start)),
   (iv) line-of-sight turn pruning, (v) cubic-spline smoothing only at turns.
2. **Methodology.** Grid-map bidirectional A* with the five components above; Euclid/Manhattan switch for distance; w = eta = 0.5.
3. **Datasets.** None external. Four hand-made maps (20, 40, 60, 80) + four 20x20 tuning maps, available only as figures (not as files).
   Recovered by digitising (see DATASET.md).
4. **Tools/resources.** Paper: MATLAB 2018b. Ours: Python 3, NumPy, SciPy (CubicSpline), Matplotlib; laptop CPU. Full study ~1 min + ~25 s random-map study.
5. **Feasible?** Yes, highly: small extension of A*, small grids, no training, no GPU.
6. **Enough detail?** Partly. Equations (1)-(11), pruning and smoothing procedures are implementable. Not enough: see 7.
7. **Missing / unclear / hard to reproduce.**
   - 5 extra cells of the 13-neighbourhood (assumed: outer-ring cells of the 5x5 block facing the target quadrant).
   - Map coordinates, start and goal (recovered from figures).
   - Definition of "number of nodes" (expanded vs visited) and of turns/angles (before/after smoothing). Our generated-node counts are close to the paper's, expanded counts are not.
   - Whether heuristic keys are refreshed when the opposite front moves (ablation: refresh makes VNS-BA* 3-75x slower).
   - Meeting / termination rule of the two fronts.
   - Baselines [28] and [29] only named; re-implemented here as stand-ins.
   - Hardware and timing protocol; reported times (4-300 s for <= 80x80) imply an unoptimised implementation.
   - Spline control-point spacing.
   - 6 of 80 entries of Table 6 are inconsistent with Tables 2-5 (`python tools/check_paper_table6.py`).
