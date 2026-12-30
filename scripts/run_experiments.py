"""Compare the extensive form with multi-cut and single-cut Benders.

    python scripts/run_experiments.py

Settings are in config.py. Periods, scenarios and seed can also be given here:

    python scripts/run_experiments.py --periods 12 --scenarios 10 20
"""

import argparse
import csv
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import config
from benders import solve_benders
from extensive_form import solve_extensive_form
from instance import generate_instance

RESULTS = ROOT / "results"


def plot_times(times, scenarios, nT):
    fig, ax = plt.subplots(figsize=(7, 4))
    for (method, seconds), marker in zip(times.items(), "osD"):
        ax.plot(scenarios, seconds, marker=marker, label=method)
    ax.set_yscale("log")
    ax.set_xlabel("Number of scenarios")
    ax.set_ylabel("Time (s)")
    ax.set_title(f"{nT} periods")
    ax.legend()
    fig.tight_layout()
    fig.savefig(RESULTS / f"time_P{nT}.png", dpi=150)
    plt.close(fig)


def plot_bounds(runs, optimum, nT, nS):
    """Best bounds after each Benders iteration, one panel per method."""
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), sharey=True)
    for ax, (method, res) in zip(axes, runs.items()):
        iterations = range(1, len(res.lower) + 1)
        ax.plot(iterations, res.upper, color="tab:orange", label="upper bound")
        ax.plot(iterations, res.lower, color="tab:blue", label="lower bound")
        ax.axhline(optimum, color="black", lw=0.8, ls="--", label="optimal cost")
        ax.set_title(f"{method}, {len(res.lower)} iterations")
        ax.set_xscale("log")
        ax.set_xlabel("Iteration")
    axes[0].set_ylabel("Cost")
    axes[0].set_ylim(0, 2 * optimum)
    axes[1].legend()
    fig.suptitle(f"{nT} periods, {nS} scenarios")
    fig.tight_layout()
    fig.savefig(RESULTS / f"bounds_P{nT}_S{nS}.png", dpi=150)
    plt.close(fig)


def run(nT, scenarios, seed):
    rows = []
    times = {"extensive form": [], "multi-cut": [], "single-cut": []}
    for nS in scenarios:
        inst = generate_instance(nT, nS, seed)
        limits = {"mip_gap": config.MIP_GAP, "time_limit": config.TIME_LIMIT}
        runs = {
            "extensive form": solve_extensive_form(inst, **limits),
            "multi-cut": solve_benders(inst, "multi", **limits),
            "single-cut": solve_benders(inst, "single", **limits),
        }
        for method, res in runs.items():
            iterations = len(res.lower) or ""
            times[method].append(res.time)
            rows.append(
                [nT, nS, method, f"{res.obj:.2f}", f"{res.gap:.1e}", iterations, f"{res.time:.2f}"]
            )
            print(
                f"{nT} periods, {nS} scenarios, {method:14} {res.obj:14.2f}  "
                f"gap {res.gap:.1e} {iterations:>5} {res.time:7.2f}s"
            )
        optimum = runs.pop("extensive form").obj
        plot_bounds(runs, optimum, nT, nS)

    plot_times(times, scenarios, nT)
    with open(RESULTS / f"comparison_P{nT}.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            ["periods", "scenarios", "method", "objective", "gap", "iterations", "seconds"]
        )
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--periods", type=int, nargs="+", default=config.PERIODS)
    parser.add_argument("--scenarios", type=int, nargs="+", default=config.SCENARIOS)
    parser.add_argument("--seed", type=int, default=config.SEED)
    args = parser.parse_args()

    license_file = ROOT / config.LICENSE_FILE
    if license_file.exists():
        os.environ.setdefault("GRB_LICENSE_FILE", str(license_file))

    RESULTS.mkdir(exist_ok=True)
    # The first solve includes Gurobi's startup time, so do one that is not timed
    solve_extensive_form(generate_instance(2, 2))
    for nT in args.periods:
        run(nT, args.scenarios, args.seed)


if __name__ == "__main__":
    main()
