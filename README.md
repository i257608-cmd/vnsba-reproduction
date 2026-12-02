# VNS-BA* Reproduction

Advanced AI, Assignment 2. This is an independent re-implementation and reproduction study of:

> P. Li, Y. Li, X. Dai, "VNS-BA*: An Improved Bidirectional A* Path Planning Algorithm Based on Variable
> Neighborhood Search," *Sensors* 24(21), 6929, 2024.

The authors did not publish code. Everything here was written from the paper text, and the test maps were
digitised from the paper's figures.

## Repository contents

| Path | What it is |
|---|---|
| [`vnsba_reproduction/`](vnsba_reproduction/) | Python code, maps, experiments, results and report sources ([details](vnsba_reproduction/README.md)) |
| `25I-7608_Muhammad_Haseeb_IEEE_Report.pdf` | Final report (IEEE format) |
| `25I-7608_Muhammad_Haseeb_Assignment_Submission.zip` | Submitted bundle |
| `Assignment 1.pdf`, `Assignment 1 Research Paper.rar` | Assignment brief and the earlier paper-selection material |
| `VIVA_PREP.md` | Viva questions and answers |

## Quick start

Requires Python 3.9+.

```bash
cd vnsba_reproduction
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python tests/test_planners.py   # self-check, prints "all ok"
python run_experiments.py       # paper maps A-D, Tables 1-6 and ablation (about 10 s)
python run_random_maps.py       # 240 random maps with Wilcoxon tests (about 25 s)
python make_figures.py          # figures
```

Outputs are written to `vnsba_reproduction/results/`. All parameters are in
`vnsba_reproduction/config.json` (ω = η = 0.5).

## What is implemented

- **Planners:** A*, Improved A* (weighted A* stand-in), bidirectional A* (BA*), Improved BA*, and **VNS-BA***
  with variable 8/11/13-cell neighbourhoods and an obstacle-density-aware heuristic.
- **Post-processing:** redundant-node pruning and cubic-spline smoothing.
- **Metrics:** expanded and generated nodes, turns, turning angle, path length and run time.

## Headline results

- Plain A* matches the published path length exactly on maps A, B and C (28.627, 61.598, 59.385). This
  confirms that the digitised maps match the authors' maps.
- VNS-BA* gives the shortest path on all four maps, with 6 to 18 times fewer expanded nodes than A*.
  Turn counts are 3/5/4/12, against 4/4/4/14 in the paper.
- On 240 random maps (paired Wilcoxon test), VNS-BA* has significantly fewer turns and nodes (p < 0.001)
  and the same path length as A* and BA*.
- **Not reproduced:** the paper's wall-clock speed-up, which does not appear in Python. ω = η = 0.5 is
  optimal only on the paper's own tuning maps.
- 6 of the 80 entries in the paper's Table 6 are inconsistent with its Tables 2 to 5
  (`python tools/check_paper_table6.py`).

The assumptions and deviations behind these numbers (A1 to A9) are listed in
[`vnsba_reproduction/README.md`](vnsba_reproduction/README.md) and discussed in full in the report.

## Data

The paper uses no external dataset. The grid maps were digitised from its figures. See
[`vnsba_reproduction/DATASET.md`](vnsba_reproduction/DATASET.md). The paper is CC BY 4.0 (MDPI).
