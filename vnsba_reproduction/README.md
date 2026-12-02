# VNS-BA* re-implementation

Independent re-implementation of **P. Li, Y. Li, X. Dai, "VNS-BA*: An Improved Bidirectional A* Path
Planning Algorithm Based on Variable Neighborhood Search," Sensors 24(21), 6929, 2024.**
No source code is published for this paper; everything here was written from the paper text.

## Run
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python tests/test_planners.py        # self-check, prints "all ok"
python run_experiments.py            # ~10 s; paper tables 1-6 + ablation  -> results/
python run_random_maps.py            # ~25 s; 240 random maps + Wilcoxon   -> results/
python make_figures.py               # schematic figures (add path/to/paper.pdf for digitisation_check.png)
python report/build_report.py        # rebuilds report/report.tex and the Word report from results/
# optional, only to re-digitise the maps from the paper PDF:  pip install pymupdf pillow
#   python tools/digitize_maps.py path/to/sensors-24-06929.pdf
```

## Layout
| file | purpose |
|---|---|
| `vnsba/env.py` | grid, line of sight, obstacle density (Eq. 6), Euclid/Manhattan switch (Sec. 2) |
| `vnsba/planners.py` | A*, Improved A* (stand-in), BA*, Improved BA* (stand-in), **VNS-BA*** |
| `vnsba/postprocess.py` | pruning (Sec. 3.3), cubic-spline smoothing (Sec. 3.4), metrics |
| `vnsba/maps.py`, `vnsba/data/*.txt` | maps A-D + tuning maps T1-T4 digitised from the paper's figures; random-map generator |
| `vnsba/paper_results.py` | published Tables 1-5 |
| `run_experiments.py`, `run_random_maps.py` | paper reproduction; multi-seed study (all parameters in `config.json`) |
| `tools/` | `digitize_maps.py` (map extraction), `check_paper_table6.py` (paper consistency check) |
| `report/` | `report.tex` (IEEEtran), Word report, `content.py` (single source), `build_report.py` |
| `DATASET.md`, `FEASIBILITY_ANALYSIS.md`, `VIVA_PREP.md` | dataset info, assignment section-3 answers, viva Q&A |
| `LEARNING_GUIDE.md` | step-by-step beginner explanation |

Outputs: `results.csv`, `comparison.csv` (published vs ours vs diff), `table6.csv`, `omega_eta.csv`/`.png`
(Table 1 reproduction), `ablation.csv`, `table6_comparison.csv`, `random_*.csv/png`, `environment.txt` (library versions), `map_A..D.png`, `figures/`.

## Parameters
All parameters live in `config.json` (omega = eta = 0.5, Improved-A* weight 1.5, spline samples 15, timing repetitions 10, random-map sizes/densities/seeds).
Spline control spacing d = min(1.5, 0.25 x shorter leg). Timing = median of repetitions. All planners are deterministic; the only seeded part is random-map generation (seeds 0-19).

## Assumptions / deviations (full list in report)
- **A1 Maps.** The paper gives maps only as figures; we digitised them (`tools/digitize_maps.py`). Our A* path lengths equal the published ones on 3 of 4 maps. A few cells may be misread.
- **A2 13-neighbourhood.** The 5 extra cells are not specified; we use the 5 outer-ring cells of the 5x5 block facing the target's quadrant. The 11-neighbourhood adds cells 2,3,4 steps along the axis.
- **A3 Improved A\* [28].** Not described in detail; stand-in = weighted A* (w = 1.5).
- **A4 Improved BA\* [29].** Re-built from the paper's description: alternating bidirectional search, 8-neighbourhood, h = e^rho * d(n, opposite current).
- **A5 Heuristic keys** are fixed when a node is pushed (standard heap A*). `rekey=True` ablation re-scores the open list every pop.
- **A6 Termination.** Search stops when a node generated/popped by one side is already known to the other side.
- **A7 Metrics.** nodes = expanded nodes (both sides), plus `generated` (distinct nodes ever opened; closer to the paper's counts); turns/angles from the pruned polyline (before spline); length from the smoothed curve; diagonal corner touching allowed (paper Sec. 2).
- **A8 Time.** Paper used MATLAB 2018b (seconds); ours is Python (milliseconds). We report total time and search-only time. Compare ratios, not absolute values.
- **A9 Spline spacing** not given in the paper; d = min(1.5, 0.25 x shorter leg), 15 samples.

## Headline results (see `results/` and the report)
- Our plain A* equals the published A* path length on maps A, B, C (28.627, 61.598, 59.385).
- VNS-BA* turns 3/5/4/12 (paper 4/4/4/14); shortest path on all four maps; 6-18x fewer expanded nodes than A*.
- 240 random maps, paired Wilcoxon: significantly fewer turns and nodes (p < 0.001), path length equal to A*/BA*.
- Not reproduced: wall-clock speed-up in Python (spline fitting and heuristic overhead); omega = eta = 0.5 optimal only on the paper's tuning maps.
- 6 of 80 entries of the paper's Table 6 are inconsistent with its Tables 2-5 (`python tools/check_paper_table6.py`).
