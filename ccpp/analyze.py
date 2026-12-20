"""Post-benchmark statistical analysis: Wilcoxon tests, lambda sensitivity, scaling slopes, exact ablation."""

from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from itertools import combinations
from pathlib import Path
from statistics import mean, median

from .stats import iqr, log_log_slope, wilcoxon_signed_rank

DEFAULT_LAMBDAS = (0.0, 0.5, 1.0, 2.0, 5.0, 10.0)
WILCOXON_METRICS = (
    "median_turns_90",
    "median_steps",
    "median_completion_time_s",
    "median_energy_j",
    "median_overlap_pct",
    "median_runtime_ms",
    "peak_memory_kb",
)


def _to_float(value: str | None) -> float | None:
    if value is None or value == "":
        return None
    return float(value)


def load_summary(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def common_complete_cases(rows: list[dict], planners: list[str]) -> list[str]:
    by_case: dict[str, set[str]] = defaultdict(set)
    order: list[str] = []
    for row in rows:
        case = row["case"]
        if case not in by_case:
            order.append(case)
        if row["complete"] == row["trials"] and int(row["trials"]) > 0:
            by_case[case].add(row["planner"])
    target = set(planners)
    return [case for case in order if target.issubset(by_case[case])]


def compute_wilcoxon_table(rows: list[dict]) -> list[dict]:
    planners = sorted({row["planner"] for row in rows})
    lookup = {(row["case"], row["planner"]): row for row in rows}
    output: list[dict] = []
    for planner_a, planner_b in combinations(planners, 2):
        cases = common_complete_cases(rows, [planner_a, planner_b])
        if not cases:
            continue
        for metric in WILCOXON_METRICS:
            xs: list[float] = []
            ys: list[float] = []
            for case in cases:
                va = _to_float(lookup[(case, planner_a)].get(metric))
                vb = _to_float(lookup[(case, planner_b)].get(metric))
                if va is not None and vb is not None:
                    xs.append(va)
                    ys.append(vb)
            if not xs:
                continue
            res = wilcoxon_signed_rank(xs, ys)
            output.append(
                {
                    "planner_a": planner_a,
                    "planner_b": planner_b,
                    "metric": metric,
                    "common_complete_cases": len(xs),
                    "n_nonzero": res.n_nonzero,
                    "median_a": round(float(median(xs)), 4),
                    "iqr_a": round(iqr(xs), 4),
                    "median_b": round(float(median(ys)), 4),
                    "iqr_b": round(iqr(ys), 4),
                    "median_diff_a_minus_b": round(res.median_diff, 4),
                    "w_statistic": round(res.statistic, 4),
                    "p_value": round(res.p_value, 6),
                    "effect_size_r": round(res.effect_size_r, 4),
                    "test_method": res.method,
                }
            )
    return output


def compute_sensitivity(
    rows: list[dict], lambdas: tuple[float, ...] = DEFAULT_LAMBDAS
) -> tuple[list[dict], list[dict]]:
    planners = sorted({row["planner"] for row in rows})
    cases = common_complete_cases(rows, planners)
    lookup = {(row["case"], row["planner"]): row for row in rows}
    sensitivity_rows: list[dict] = []
    crossover_rows: list[dict] = []
    if not cases:
        return sensitivity_rows, crossover_rows

    planner_steps = {
        p: [float(lookup[(c, p)]["median_steps"]) for c in cases] for p in planners
    }
    planner_turns = {
        p: [float(lookup[(c, p)]["median_turns_90"]) for c in cases] for p in planners
    }

    for lam in lambdas:
        scored = []
        for p in planners:
            costs = [s + lam * t for s, t in zip(planner_steps[p], planner_turns[p])]
            scored.append((mean(costs), median(costs), iqr(costs), p))
        scored.sort(key=lambda item: item[0])
        for rank, (mean_c, med_c, iqr_c, p) in enumerate(scored, start=1):
            sensitivity_rows.append(
                {
                    "lambda": lam,
                    "planner": p,
                    "common_complete_cases": len(cases),
                    "mean_cost": round(mean_c, 4),
                    "median_cost": round(med_c, 4),
                    "iqr_cost": round(iqr_c, 4),
                    "rank_by_mean": rank,
                }
            )

    for pa, pb in combinations(planners, 2):
        dl = mean(planner_steps[pa]) - mean(planner_steps[pb])
        dt = mean(planner_turns[pa]) - mean(planner_turns[pb])
        if dt != 0.0:
            lam_star = -dl / dt
            if lam_star > 0:
                better_below = pa if dl < 0 else pb
                better_above = pb if dl < 0 else pa
                crossover_rows.append(
                    {
                        "planner_a": pa,
                        "planner_b": pb,
                        "common_complete_cases": len(cases),
                        "mean_steps_diff": round(dl, 4),
                        "mean_turns_diff": round(dt, 4),
                        "crossover_lambda": round(lam_star, 4),
                        "better_below_lambda": better_below,
                        "better_above_lambda": better_above,
                    }
                )
    return sensitivity_rows, crossover_rows


def compute_scaling_slopes(rows: list[dict]) -> list[dict]:
    groups: dict[tuple[str, str], list[tuple[float, float]]] = defaultdict(list)
    for row in rows:
        rt = _to_float(row.get("median_runtime_ms"))
        if row["complete"] == row["trials"] and rt is not None and rt > 0:
            groups[(row["planner"], row["family"])].append((float(row["reachable_cells"]), rt))
    output: list[dict] = []
    for (planner, family), pts in sorted(groups.items()):
        fit = log_log_slope([p[0] for p in pts], [p[1] for p in pts])
        if fit is None:
            continue
        output.append(
            {
                "planner": planner,
                "family": family,
                "cases": fit.count,
                "empirical_slope": round(fit.slope, 4),
                "intercept": round(fit.intercept, 4),
                "r_squared": round(fit.r_squared, 4),
            }
        )
    return output


def compute_exact_ablation(rows: list[dict]) -> list[dict]:
    seen_cases: set[str] = set()
    output: list[dict] = []
    for row in rows:
        case = row["case"]
        if case in seen_cases or not row.get("exact_expanded"):
            continue
        seen_cases.add(case)
        astar_exp = int(row["exact_expanded"])
        dijk_exp = int(row["dijkstra_expanded"]) if row.get("dijkstra_expanded") else None
        astar_ms = _to_float(row.get("exact_runtime_ms"))
        dijk_ms = _to_float(row.get("dijkstra_runtime_ms"))
        output.append(
            {
                "case": case,
                "family": row["family"],
                "reachable_cells": int(row["reachable_cells"]),
                "optimal_cost": int(row["optimal_cost"]),
                "exact_method": row["exact_method"],
                "exact_expanded": astar_exp,
                "exact_runtime_ms": round(astar_ms, 4) if astar_ms is not None else None,
                "dijkstra_expanded": dijk_exp,
                "dijkstra_runtime_ms": round(dijk_ms, 4) if dijk_ms is not None else None,
                "expansion_reduction_x": round(dijk_exp / astar_exp, 2) if (dijk_exp and astar_exp) else None,
                "speedup_x": round(dijk_ms / astar_ms, 2) if (dijk_ms and astar_ms and astar_ms > 0) else None,
            }
        )
    return output


def _write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("summary", type=Path, help="Path to summary.csv produced by ccpp.run")
    parser.add_argument("--out", type=Path, required=True, help="Output directory for analysis CSVs")
    parser.add_argument(
        "--lambdas",
        type=float,
        nargs="+",
        default=list(DEFAULT_LAMBDAS),
        help="Turn weights lambda for J = L + lambda * T_90 sensitivity sweep",
    )
    args = parser.parse_args()

    rows = load_summary(args.summary)
    args.out.mkdir(parents=True, exist_ok=True)

    wilcoxon_rows = compute_wilcoxon_table(rows)
    sensitivity_rows, crossover_rows = compute_sensitivity(rows, tuple(args.lambdas))
    slope_rows = compute_scaling_slopes(rows)
    exact_rows = compute_exact_ablation(rows)

    _write_csv(args.out / "stats_wilcoxon.csv", wilcoxon_rows)
    _write_csv(args.out / "sensitivity_lambda.csv", sensitivity_rows)
    _write_csv(args.out / "crossovers.csv", crossover_rows)
    _write_csv(args.out / "scaling_slopes.csv", slope_rows)
    _write_csv(args.out / "exact_ablation.csv", exact_rows)

    print(
        f"Analysis written to {args.out}: "
        f"{len(wilcoxon_rows)} Wilcoxon tests, "
        f"{len(sensitivity_rows)} sensitivity rows ({len(crossover_rows)} crossovers), "
        f"{len(slope_rows)} scaling fits, "
        f"{len(exact_rows)} exact solver rows."
    )


if __name__ == "__main__":
    main()
