import argparse
import csv
import importlib
import json
import platform
import random
import sys
from collections import defaultdict
from pathlib import Path
from statistics import median
from time import perf_counter_ns
from typing import Callable, Iterable

from .baseline import dfs_walk
from .cases import Case, load_cases, pilot_cases
from .evaluate import measure_path
from .exact import MAX_EXACT_CELLS, solve_exact
from .grid import Cell, Grid

Planner = Callable[[Grid, Cell], Iterable[Cell]]


def load_planner(spec: str) -> tuple[str, Planner]:
    name, equals, reference = spec.partition("=")
    module, colon, attribute = reference.partition(":")
    if not (equals and colon and name and module and attribute):
        raise ValueError("Planner syntax must be LABEL=module:function")
    planner = getattr(importlib.import_module(module), attribute)
    if not callable(planner):
        raise ValueError(f"Planner is not callable: {reference}")
    return name, planner


def benchmark(
    cases: list[Case], planners: dict[str, Planner], repeats: int, seed: int,
    turn_weight: int, export_paths: bool,
) -> tuple[list[dict], list[dict]]:
    runs = []
    paths = []
    for case_index, case in enumerate(cases):
        reachable = case.grid.reachable(case.start)
        exact = solve_exact(case.grid, case.start, turn_weight) if len(reachable) <= MAX_EXACT_CELLS else None
        for name, planner in planners.items():
            path_saved = False
            for trial in range(repeats):
                trial_seed = seed + case_index * repeats + trial
                random.seed(trial_seed)
                row = {
                    "case": case.name, "family": case.family, "source": case.provenance,
                    "height": case.grid.height, "width": case.grid.width, "reachable_cells": len(reachable),
                    "planner": name, "trial": trial + 1, "seed": trial_seed, "status": "error",
                    "coverage_pct": None, "steps": None, "turns_90": None, "overlap_pct": None,
                    "runtime_ms": None, "cost": None,
                    "optimal_cost": exact.cost if exact else None,
                    "optimality_gap_pct": None, "error": "",
                }
                try:
                    started = perf_counter_ns()
                    route = tuple(tuple(cell) for cell in planner(case.grid, case.start))
                    row["runtime_ms"] = (perf_counter_ns() - started) / 1_000_000
                    metrics = measure_path(case.grid, case.start, route, reachable)
                except Exception as error:
                    row["error"] = f"{type(error).__name__}: {error}"
                    runs.append(row)
                    continue
                row.update(
                    status="complete" if metrics.complete else "partial",
                    coverage_pct=100 * metrics.coverage_ratio, steps=metrics.steps,
                    turns_90=metrics.turns_90, overlap_pct=100 * metrics.overlap_ratio,
                    cost=metrics.cost(turn_weight),
                )
                if metrics.complete and exact:
                    if row["cost"] < exact.cost:
                        raise RuntimeError(f"Exact solver cost disagrees with evaluator on {case.name}")
                    row["optimality_gap_pct"] = 100 * (row["cost"] - exact.cost) / exact.cost if exact.cost else 0.0
                runs.append(row)
                if export_paths and not path_saved:
                    paths.append({
                        "case": case.name, "planner": name, "status": row["status"],
                        "grid": case.grid.rows, "start": case.start, "path": route,
                        "optimal_path": exact.path if exact else None,
                    })
                    path_saved = True
    return runs, paths


def summarize(runs: list[dict]) -> list[dict]:
    groups = defaultdict(list)
    for row in runs:
        groups[(row["case"], row["planner"])].append(row)
    results = []
    for rows in groups.values():
        first = rows[0]
        complete = [row for row in rows if row["status"] == "complete"]
        valid = [row for row in rows if row["status"] != "error"]
        summary = {key: first[key] for key in (
            "case", "family", "source", "height", "width", "reachable_cells", "planner"
        )}
        summary.update(
            trials=len(rows), complete=len(complete), partial=len(valid) - len(complete),
            errors=len(rows) - len(valid), optimal_cost=first["optimal_cost"],
        )
        for key in ("coverage_pct", "runtime_ms"):
            values = [row[key] for row in valid]
            summary[f"median_{key}"] = median(values) if values else None
        for key in ("steps", "turns_90", "overlap_pct", "cost", "optimality_gap_pct"):
            values = [row[key] for row in complete if row[key] is not None]
            summary[f"median_{key}"] = median(values) if values else None
        results.append(summary)
    return results


def write_csv(path: Path, rows: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    parser = argparse.ArgumentParser(description="Benchmark closed coverage paths on four-neighbor grids.")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--pilot", action="store_true", help="Use the bundled synthetic smoke cases")
    source.add_argument("--cases", type=Path, help="JSON manifest for a reproducible evaluation")
    parser.add_argument("--planner", action="append", default=[], metavar="LABEL=module:function")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--seed", type=int, default=20261210)
    parser.add_argument("--turn-weight", type=int, default=1)
    parser.add_argument("--save-paths", action="store_true")
    args = parser.parse_args()
    if args.repeats < 1 or args.turn_weight < 0:
        parser.error("Repeats must be positive and the turn weight must be non-negative")
    try:
        cases = pilot_cases() if args.pilot else load_cases(args.cases)
        candidates = [load_planner(spec) for spec in args.planner]
        planners = dict(candidates or [("DFS reference", dfs_walk)])
        if candidates and len(planners) != len(candidates):
            raise ValueError("Planner labels must be unique")
    except (ValueError, OSError, ImportError, AttributeError, TypeError, KeyError) as error:
        parser.error(str(error))

    results, paths = benchmark(cases, planners, args.repeats, args.seed, args.turn_weight, args.save_paths)
    args.out.mkdir(parents=True, exist_ok=True)
    write_csv(args.out / "runs.csv", results)
    write_csv(args.out / "summary.csv", summarize(results))
    metadata = {
        "suite": "synthetic pilot" if args.pilot else str(args.cases),
        "python": platform.python_version(), "platform": platform.platform(), "machine": platform.machine(),
        "seed": args.seed, "turn_weight": args.turn_weight, "repeats": args.repeats,
        "planner_specs": args.planner or ["DFS reference=ccpp.baseline:dfs_walk"],
    }
    (args.out / "environment.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    if args.save_paths:
        (args.out / "paths.json").write_text(json.dumps(paths) + "\n", encoding="utf-8")

    errors = sum(row["status"] == "error" for row in results)
    complete = sum(row["status"] == "complete" for row in results)
    print(f"{len(results)} runs, {complete} complete, {len(results) - complete - errors} partial, {errors} errors")
    return int(errors > 0)


if __name__ == "__main__":
    sys.exit(main())
