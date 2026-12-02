"""Shared helpers for the experiment scripts."""
import csv
import json
import platform
import statistics
from pathlib import Path

import numpy as np
import scipy

from .postprocess import length, turn_stats

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results"
OUT.mkdir(exist_ok=True)


def load_config():
    return json.loads((ROOT / "config.json").read_text())


def evaluate(fn, env, S, G, reps):
    """Run a planner `reps` times (deterministic, so only timing varies); return (Result, metrics)."""
    r = fn(env, S, G)
    if not r.found:
        return None
    runs = [r] + [fn(env, S, G) for _ in range(reps - 1)]
    times, stimes = [x.seconds for x in runs], [x.search_seconds for x in runs]
    turns, ang = turn_stats(r.final)
    return r, dict(nodes=r.expanded, turns=turns, angles=round(ang, 3),
                   time=statistics.median(times), length=round(length(r.curve), 3), evals=r.evals, generated=r.generated,
                   search_time=statistics.median(stimes))


def dump(name, rows):
    with open(OUT / name, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def _hardware():
    import os, subprocess
    try:  # macOS
        q = lambda k: subprocess.run(["sysctl", "-n", k], capture_output=True, text=True, check=True).stdout.strip()
        return f"{q('machdep.cpu.brand_string')}, {int(q('hw.memsize')) // 2**30} GB RAM, {q('hw.ncpu')} cores"
    except Exception:
        return f"{platform.processor() or platform.machine()}, {os.cpu_count()} cores"


def write_environment():
    import matplotlib
    (OUT / "environment.txt").write_text(
        f"python {platform.python_version()}\nnumpy {np.__version__}\nscipy {scipy.__version__}\n"
        f"matplotlib {matplotlib.__version__}\nplatform {platform.platform()}\nhardware {_hardware()}\n")
