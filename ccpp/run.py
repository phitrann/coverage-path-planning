from __future__ import annotations

import argparse
import csv
import gc
import importlib
import json
import os
import platform
import random
import sys
import tracemalloc
from collections import defaultdict
from dataclasses import asdict
from itertools import product
from pathlib import Path
from statistics import median
from time import perf_counter_ns
from typing import Callable, Iterable

from .baseline import dfs_walk
from .cases import Case, load_cases, pilot_cases
from .evaluate import DEFAULT_EXECUTION_MODEL, ExecutionModel, measure_path
from .exact import MAX_EXACT_CELLS, ExactResult, solve_exact
from .grid import Cell, Grid
from .stats import iqr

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


def _measure_peak_memory_kb(planner: Planner, grid: Grid, start: Cell, seed: int) -> float | None:
    """Dedicated untimed pass to measure peak Python heap allocation without skewing runtime."""
    random.seed(seed)
    gc.collect()  # Xóa free list: tuple dùng lại từ đó không được tracemalloc đếm, làm số đo phụ thuộc thứ tự chạy.
    tracemalloc.start()
    try:
        tuple(tuple(cell) for cell in planner(grid, start))
        _, peak_bytes = tracemalloc.get_traced_memory()
        return peak_bytes / 1024.0
    except Exception:
        return None
    finally:
        tracemalloc.stop()


def benchmark(
    cases: list[Case],
    planners: dict[str, Planner],
    repeats: int,
    seed: int,
    turn_weight: int,
    export_paths: bool,
    execution_model: ExecutionModel = DEFAULT_EXECUTION_MODEL,
    measure_memory: bool = True,
    exact_method: str = "astar",
    exact_max_cells: int = MAX_EXACT_CELLS,
) -> tuple[list[dict], list[dict]]:
    if exact_method not in ("astar", "dijkstra", "both", "none"):
        raise ValueError("exact_method must be one of: astar, dijkstra, both, none")

    runs: list[dict] = []
    paths: list[dict] = []
    prepared = []
    saved: set[tuple[int, str]] = set()
    for case_index, case in enumerate(cases):
        reachable = case.grid.reachable(case.start)
        exact: ExactResult | None = None
        dijkstra_ref: ExactResult | None = None
        if exact_method != "none" and len(reachable) <= exact_max_cells:
            if exact_method == "both":
                exact = solve_exact(case.grid, case.start, turn_weight, method="astar", max_cells=exact_max_cells)
                dijkstra_ref = solve_exact(
                    case.grid, case.start, turn_weight, method="dijkstra", max_cells=exact_max_cells
                )
                if exact.cost != dijkstra_ref.cost:
                    raise RuntimeError(
                        f"A* exact cost ({exact.cost}) disagrees with Dijkstra ({dijkstra_ref.cost}) on {case.name}"
                    )
            else:
                exact = solve_exact(
                    case.grid, case.start, turn_weight, method=exact_method, max_cells=exact_max_cells
                )

        peaks = {
            name: _measure_peak_memory_kb(planner, case.grid, case.start, seed + case_index * repeats)
            if measure_memory
            else None
            for name, planner in planners.items()
        }
        prepared.append((reachable, exact, dijkstra_ref, peaks))

    # Mỗi vòng chạy mọi bản đồ một lần. Nếu chạy hết các lần lặp của một bản đồ rồi mới sang bản đồ khác,
    # lúc máy chậm chỉ rơi vào vài cỡ bản đồ và làm lệch hệ số góc log-log.
    for trial in range(repeats):
        for case_index, case in enumerate(cases):
            reachable, exact, dijkstra_ref, peaks = prepared[case_index]
            for name, planner in planners.items():
                trial_seed = seed + case_index * repeats + trial
                random.seed(trial_seed)
                row = {
                    "case": case.name,
                    "family": case.family,
                    "source": case.provenance,
                    "height": case.grid.height,
                    "width": case.grid.width,
                    "reachable_cells": len(reachable),
                    "planner": name,
                    "trial": trial + 1,
                    "seed": trial_seed,
                    "status": "error",
                    "coverage_pct": None,
                    "steps": None,
                    "turns_90": None,
                    "overlap_pct": None,
                    "completion_time_s": None,
                    "energy_j": None,
                    "runtime_ms": None,
                    "peak_memory_kb": peaks[name],
                    "cost": None,
                    "optimal_cost": exact.cost if exact else None,
                    "exact_method": exact.method if exact else None,
                    "exact_expanded": exact.expanded if exact else None,
                    "exact_runtime_ms": exact.runtime_ms if exact else None,
                    "dijkstra_expanded": dijkstra_ref.expanded if dijkstra_ref else None,
                    "dijkstra_runtime_ms": dijkstra_ref.runtime_ms if dijkstra_ref else None,
                    "optimality_gap_pct": None,
                    "error": "",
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
                    coverage_pct=100 * metrics.coverage_ratio,
                    steps=metrics.steps,
                    turns_90=metrics.turns_90,
                    overlap_pct=100 * metrics.overlap_ratio,
                    completion_time_s=metrics.completion_time(execution_model),
                    energy_j=metrics.energy(execution_model),
                    cost=metrics.cost(turn_weight),
                )
                if metrics.complete and exact:
                    if row["cost"] < exact.cost:
                        raise RuntimeError(f"Exact solver cost disagrees with evaluator on {case.name}")
                    row["optimality_gap_pct"] = (
                        100 * (row["cost"] - exact.cost) / exact.cost if exact.cost else 0.0
                    )
                runs.append(row)
                if export_paths and (case_index, name) not in saved:
                    paths.append(
                        {
                            "case": case.name,
                            "family": case.family,
                            "planner": name,
                            "status": row["status"],
                            "coverage_pct": row["coverage_pct"],
                            "steps": row["steps"],
                            "turns_90": row["turns_90"],
                            "overlap_pct": row["overlap_pct"],
                            "completion_time_s": row["completion_time_s"],
                            "energy_j": row["energy_j"],
                            "cost": row["cost"],
                            "optimal_cost": row["optimal_cost"],
                            "grid": case.grid.rows,
                            "start": case.start,
                            "path": route,
                            "optimal_path": exact.path if exact else None,
                        }
                    )
                    saved.add((case_index, name))
    order = {(case.name, name): i for i, (case, name) in enumerate(product(cases, planners))}
    runs.sort(key=lambda row: order[row["case"], row["planner"]])
    return runs, paths


def summarize(runs: list[dict]) -> list[dict]:
    groups = defaultdict(list)
    for row in runs:
        groups[(row["case"], row["planner"])].append(row)
    results: list[dict] = []
    for rows in groups.values():
        first = rows[0]
        complete = [row for row in rows if row["status"] == "complete"]
        valid = [row for row in rows if row["status"] != "error"]
        summary = {
            key: first[key]
            for key in (
                "case",
                "family",
                "source",
                "height",
                "width",
                "reachable_cells",
                "planner",
            )
        }
        summary.update(
            trials=len(rows),
            complete=len(complete),
            partial=len(valid) - len(complete),
            errors=len(rows) - len(valid),
            optimal_cost=first["optimal_cost"],
            exact_method=first.get("exact_method"),
            exact_expanded=first.get("exact_expanded"),
            exact_runtime_ms=first.get("exact_runtime_ms"),
            dijkstra_expanded=first.get("dijkstra_expanded"),
            dijkstra_runtime_ms=first.get("dijkstra_runtime_ms"),
            peak_memory_kb=first.get("peak_memory_kb"),
        )
        for key in ("coverage_pct", "runtime_ms"):
            values = [row[key] for row in valid if row[key] is not None]
            summary[f"median_{key}"] = median(values) if values else None
            summary[f"iqr_{key}"] = iqr(values) if values else None
        for key in (
            "steps",
            "turns_90",
            "overlap_pct",
            "completion_time_s",
            "energy_j",
            "cost",
            "optimality_gap_pct",
        ):
            values = [row[key] for row in complete if row[key] is not None]
            summary[f"median_{key}"] = median(values) if values else None
            summary[f"iqr_{key}"] = iqr(values) if values else None
        results.append(summary)
    return results


def write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        return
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
    parser.add_argument("--move-time", type=float, default=DEFAULT_EXECUTION_MODEL.move_time_s)
    parser.add_argument("--turn-time", type=float, default=DEFAULT_EXECUTION_MODEL.turn_time_s)
    parser.add_argument("--move-energy", type=float, default=DEFAULT_EXECUTION_MODEL.move_energy_j)
    parser.add_argument("--turn-energy", type=float, default=DEFAULT_EXECUTION_MODEL.turn_energy_j)
    parser.add_argument("--exact-method", choices=("astar", "dijkstra", "both", "none"), default="astar")
    parser.add_argument("--exact-max-cells", type=int, default=MAX_EXACT_CELLS)
    parser.add_argument("--no-memory", action="store_true", help="Skip untimed tracemalloc peak memory pass")
    parser.add_argument("--save-paths", action="store_true")
    args = parser.parse_args()
    if args.repeats < 1 or args.turn_weight < 0 or args.exact_max_cells < 1:
        parser.error("Repeats/exact-max-cells must be positive and turn-weight must be non-negative")
    try:
        execution_model = ExecutionModel(
            move_time_s=args.move_time,
            turn_time_s=args.turn_time,
            move_energy_j=args.move_energy,
            turn_energy_j=args.turn_energy,
        )
        cases = pilot_cases() if args.pilot else load_cases(args.cases)
        candidates = [load_planner(spec) for spec in args.planner]
        planners = dict(candidates or [("DFS reference", dfs_walk)])
        if candidates and len(planners) != len(candidates):
            raise ValueError("Planner labels must be unique")
    except (ValueError, OSError, ImportError, AttributeError, TypeError, KeyError) as error:
        parser.error(str(error))

    results, paths = benchmark(
        cases,
        planners,
        args.repeats,
        args.seed,
        args.turn_weight,
        args.save_paths,
        execution_model=execution_model,
        measure_memory=not args.no_memory,
        exact_method=args.exact_method,
        exact_max_cells=args.exact_max_cells,
    )
    args.out.mkdir(parents=True, exist_ok=True)
    write_csv(args.out / "runs.csv", results)
    write_csv(args.out / "summary.csv", summarize(results))
    metadata = {
        "suite": "synthetic pilot" if args.pilot else str(args.cases),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "cpu_count": os.cpu_count(),
        "seed": args.seed,
        "turn_weight": args.turn_weight,
        "repeats": args.repeats,
        "measure_memory": not args.no_memory,
        "exact_method": args.exact_method,
        "exact_max_cells": args.exact_max_cells,
        "execution_model": asdict(execution_model),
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
