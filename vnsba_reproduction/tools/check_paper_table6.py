"""Internal-consistency check: recompute the paper's Table 6 from its own Tables 2-5.
    python tools/check_paper_table6.py   (run from the project root)
Prints every entry whose printed value differs from the recomputed one by more than 0.1 point."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from vnsba.paper_results import PAPER

# printed Table 6: algorithm -> map -> (nodes, turns, angles, time, length) improvement %
T6 = {
 "A*": {"A": (-19.05, 42.86, 33.67, 41.31, 4.02), "B": (26.96, 55.56, 28.44, 86.80, 0.54),
        "C": (39.24, 42.86, 48.23, 95.84, 3.14), "D": (-0.85, 44.00, 39.91, 67.37, -0.39)},
 "Improved A* [28]": {"A": (-23.46, 42.86, 33.67, 29.02, 4.02), "B": (9.02, 63.63, 41.45, 80.55, 4.40),
        "C": (0.39, 42.86, 82.74, 83.11, 10.83), "D": (3.20, 48.15, 44.61, 66.38, 4.08)},
 "BA*": {"A": (-13.64, 60, 53.56, -18.47, 4.02), "B": (11.89, 66.67, 46.33, 27.40, 0.54),
        "C": (54.43, 50.00, 54.70, 94.20, 1.869), "D": (41.90, 41.67, 50.15, 55.94, -1.54)},
 "Improved BA* [29]": {"A": (-9.89, 71.43, 66.83, 21.37, 5.98), "B": (4.18, 77.78, 64.22, 39.70, 0.54),
        "C": (-7.53, 80.96, 83.53, 45.28, 6.63), "D": (9.44, 53.33, 50.15, 47.23, 2.38)},
}
names = ["nodes", "turns", "angles", "time", "length"]
bad = 0
for algo, maps in T6.items():
    for m, printed in maps.items():
        for i, p in enumerate(printed):
            o, v = PAPER[m][algo][i], PAPER[m]["VNS-BA*"][i]
            calc = 100 * (o - v) / o
            if abs(calc - p) > 0.1:
                bad += 1
                print(f"{algo:18s} map {m} {names[i]:7s} printed {p:8.2f}  recomputed {calc:8.2f}")
print(f"{bad} of 80 entries inconsistent")
