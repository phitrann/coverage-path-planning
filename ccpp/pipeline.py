"""One-command reproducible experiment pipeline: runs all suites, stats, plots, PDF/PNG export, profiling, and LaTeX tables."""

from __future__ import annotations

import argparse
import cProfile
import io
import json
import os
import platform
import pstats
import shutil
import subprocess
import sys
from dataclasses import asdict
from pathlib import Path

from .analyze import (
    DEFAULT_LAMBDAS,
    compute_exact_ablation,
    compute_scaling_slopes,
    compute_sensitivity,
    compute_wilcoxon_table,
    load_summary,
)
from .baseline import dfs_walk
from .cases import load_cases
from .evaluate import DEFAULT_EXECUTION_MODEL, ExecutionModel
from .latex_tables import (
    render_exact_gap_table,
    render_main_benchmark_table,
    render_partial_block_table,
    render_wilcoxon_table,
)
from .plot_exact import render_exact_svg
from .plot_paths import render_case_svg
from .plot_runtime import chart as render_runtime_svg
from .plot_sensitivity import render_sensitivity_svg
from .run import benchmark, load_planner, summarize, write_csv

REPO_ROOT = Path(__file__).resolve().parent.parent


def _convert_svg_outputs(svg_dir: Path, pdf_dir: Path, png_dir: Path) -> int:
    rsvg = shutil.which("rsvg-convert")
    if not rsvg:
        return 0
    pdf_dir.mkdir(parents=True, exist_ok=True)
    png_dir.mkdir(parents=True, exist_ok=True)
    count = 0
    for svg in sorted(svg_dir.glob("*.svg")):
        subprocess.run([rsvg, "-f", "pdf", str(svg), "-o", str(pdf_dir / f"{svg.stem}.pdf")], check=True)
        subprocess.run(
            [rsvg, "-d", "220", "-p", "220", "-f", "png", str(svg), "-o", str(png_dir / f"{svg.stem}.png")],
            check=True,
        )
        count += 1
    return count


def _run_suite(
    manifest_path: Path,
    planners: dict,
    out_dir: Path,
    repeats: int,
    seed: int,
    turn_weight: int,
    export_paths: bool,
    exact_method: str,
    exact_max_cells: int,
    execution_model: ExecutionModel,
) -> tuple[list[dict], list[dict]]:
    cases = load_cases(manifest_path)
    runs, paths = benchmark(
        cases,
        planners,
        repeats=repeats,
        seed=seed,
        turn_weight=turn_weight,
        export_paths=export_paths,
        execution_model=execution_model,
        measure_memory=True,
        exact_method=exact_method,
        exact_max_cells=exact_max_cells,
    )
    out_dir.mkdir(parents=True, exist_ok=True)
    write_csv(out_dir / "runs.csv", runs)
    summary = summarize(runs)
    write_csv(out_dir / "summary.csv", summary)
    if export_paths:
        (out_dir / "paths.json").write_text(json.dumps(paths) + "\n", encoding="utf-8")
    return runs, paths


def _run_profile_report(manifest_path: Path, planners: dict, out_file: Path, seed: int) -> None:
    cases = load_cases(manifest_path)
    profiler = cProfile.Profile()
    profiler.enable()
    benchmark(
        cases,
        planners,
        repeats=1,
        seed=seed,
        turn_weight=1,
        export_paths=False,
        measure_memory=False,
        exact_method="none",
    )
    profiler.disable()
    buf = io.StringIO()
    pstats.Stats(profiler, stream=buf).sort_stats("cumulative").print_stats(30)
    out_file.write_text(buf.getvalue(), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--planner", action="append", default=[], metavar="LABEL=module:function")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--repeats", type=int, default=5, help="Repeats for report.json (use >=30 if stochastic)")
    parser.add_argument("--seed", type=int, default=20261210)
    parser.add_argument("--turn-weight", type=int, default=1)
    parser.add_argument("--manifests-dir", type=Path, default=REPO_ROOT / "manifests")
    parser.add_argument("--skip-profile", action="store_true")
    args = parser.parse_args()

    candidates = [load_planner(spec) for spec in args.planner]
    planners = dict(candidates or [("DFS reference", dfs_walk)])
    if candidates and len(planners) != len(candidates):
        parser.error("Planner labels must be unique")

    out_root: Path = args.out
    out_root.mkdir(parents=True, exist_ok=True)
    svg_dir = out_root / "figs_svg"
    pdf_dir = out_root / "figs_pdf"
    png_dir = out_root / "figs_png"
    tex_dir = out_root / "latex_tables"
    svg_dir.mkdir(parents=True, exist_ok=True)
    tex_dir.mkdir(parents=True, exist_ok=True)

    # 1. Exact A* vs Dijkstra comparison (N <= 12) + Exact A* up to N = 16
    _run_suite(
        args.manifests_dir / "tiny_exact.json",
        planners,
        out_root / "tiny_cmp_12",
        repeats=1,
        seed=args.seed,
        turn_weight=args.turn_weight,
        export_paths=False,
        exact_method="both",
        exact_max_cells=12,
        execution_model=DEFAULT_EXECUTION_MODEL,
    )
    _, tiny_paths = _run_suite(
        args.manifests_dir / "tiny_exact.json",
        planners,
        out_root / "tiny_exact_16",
        repeats=1,
        seed=args.seed,
        turn_weight=args.turn_weight,
        export_paths=True,
        exact_method="astar",
        exact_max_cells=16,
        execution_model=DEFAULT_EXECUTION_MODEL,
    )

    # 2. Main 30-case MovingAI report set
    _, report_paths = _run_suite(
        args.manifests_dir / "report.json",
        planners,
        out_root / "report",
        repeats=args.repeats,
        seed=args.seed,
        turn_weight=args.turn_weight,
        export_paths=True,
        exact_method="none",
        exact_max_cells=16,
        execution_model=DEFAULT_EXECUTION_MODEL,
    )

    # 3. 6-case raw MovingAI partial-block stress set
    _, partial_paths = _run_suite(
        args.manifests_dir / "partial_block.json",
        planners,
        out_root / "partial_block",
        repeats=3,
        seed=args.seed,
        turn_weight=args.turn_weight,
        export_paths=True,
        exact_method="none",
        exact_max_cells=16,
        execution_model=DEFAULT_EXECUTION_MODEL,
    )

    # Same 30 windows without 2x2 refinement: checks conclusions that refinement could bias towards STC
    _run_suite(
        args.manifests_dir / "unrefined.json",
        planners,
        out_root / "unrefined",
        repeats=3,
        seed=args.seed,
        turn_weight=args.turn_weight,
        export_paths=False,
        exact_method="none",
        exact_max_cells=16,
        execution_model=DEFAULT_EXECUTION_MODEL,
    )

    # 4. Statistical analysis on report set + exact ablation on tiny_cmp_12
    analysis_dir = out_root / "analysis"
    analysis_dir.mkdir(parents=True, exist_ok=True)
    report_summary_rows = load_summary(out_root / "report" / "summary.csv")
    wilcoxon_rows = compute_wilcoxon_table(report_summary_rows)
    sens_rows, crossover_rows = compute_sensitivity(report_summary_rows, DEFAULT_LAMBDAS)
    slope_rows = compute_scaling_slopes(report_summary_rows)
    exact_rows_12 = compute_exact_ablation(load_summary(out_root / "tiny_cmp_12" / "summary.csv"))
    exact_rows_16 = compute_exact_ablation(load_summary(out_root / "tiny_exact_16" / "summary.csv"))
    exact_merged = list(exact_rows_12)
    seen_exact = {r["case"] for r in exact_merged}
    for r in exact_rows_16:
        if r["case"] not in seen_exact:
            exact_merged.append(r)

    write_csv(analysis_dir / "stats_wilcoxon.csv", wilcoxon_rows)
    for suite in ("report", "unrefined"):
        suite_rows = load_summary(out_root / suite / "summary.csv")
        for family in sorted({row["family"] for row in suite_rows}):
            family_rows = [row for row in suite_rows if row["family"] == family]
            write_csv(analysis_dir / f"wilcoxon_{suite}_{family}.csv", compute_wilcoxon_table(family_rows))
    write_csv(analysis_dir / "sensitivity_lambda.csv", sens_rows)
    write_csv(analysis_dir / "crossovers.csv", crossover_rows)
    write_csv(analysis_dir / "scaling_slopes.csv", slope_rows)
    write_csv(analysis_dir / "exact_ablation.csv", exact_merged)

    # 5. Figures (SVG + vector PDF + 220-DPI PNG)
    (svg_dir / "runtime_loglog.svg").write_text(
        render_runtime_svg(out_root / "report" / "summary.csv", "Runtime theo kích thước vùng phủ (MovingAI, log–log)"),
        encoding="utf-8",
    )
    if sens_rows:
        (svg_dir / "sensitivity_lambda.svg").write_text(
            render_sensitivity_svg(
                analysis_dir / "sensitivity_lambda.csv",
                analysis_dir / "crossovers.csv" if crossover_rows else None,
            ),
            encoding="utf-8",
        )
    if exact_merged:
        (svg_dir / "exact_expansions.svg").write_text(
            render_exact_svg(analysis_dir / "exact_ablation.csv"),
            encoding="utf-8",
        )

    # Render representative path comparison SVGs
    for case_name, pool in (
        ("square-16", tiny_paths),
        ("narrow-door-9", tiny_paths),
        ("room-32-01", report_paths),
        ("maze-32-01", report_paths),
        ("raw-8room-32", partial_paths),
    ):
        matched = [rec for rec in pool if rec["case"] == case_name]
        if matched:
            (svg_dir / f"path_{case_name}.svg").write_text(render_case_svg(matched), encoding="utf-8")

    converted = _convert_svg_outputs(svg_dir, pdf_dir, png_dir)

    # 6. Auto-generated LaTeX booktabs tables
    (tex_dir / "tab_main_benchmark.tex").write_text(
        render_main_benchmark_table(out_root / "report" / "summary.csv"), encoding="utf-8"
    )
    (tex_dir / "tab_unrefined.tex").write_text(
        render_main_benchmark_table(
            out_root / "unrefined" / "summary.csv",
            r"Kết quả trên 30 bản đồ không tinh chỉnh $2\times 2$ (\texttt{unrefined.json}). "
            r"Thuật toán không phủ đủ ca nào chỉ có số liệu độ phủ.",
            "tab:unrefined-auto",
        ),
        encoding="utf-8",
    )
    (tex_dir / "tab_wilcoxon.tex").write_text(
        render_wilcoxon_table(analysis_dir / "stats_wilcoxon.csv"), encoding="utf-8"
    )
    (tex_dir / "tab_partial_block.tex").write_text(
        render_partial_block_table(out_root / "partial_block" / "summary.csv"), encoding="utf-8"
    )
    (tex_dir / "tab_exact_gap.tex").write_text(
        render_exact_gap_table(out_root / "tiny_exact_16" / "summary.csv"), encoding="utf-8"
    )

    # 7. Dedicated cProfile pass on tuning.json
    if not args.skip_profile:
        _run_profile_report(args.manifests_dir / "tuning.json", planners, out_root / "profile_top.txt", args.seed)

    # 8. Provenance metadata
    meta = {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "cpu_count": os.cpu_count(),
        "seed": args.seed,
        "repeats_report": args.repeats,
        "turn_weight": args.turn_weight,
        "execution_model": asdict(DEFAULT_EXECUTION_MODEL),
        "planners": args.planner or ["DFS reference=ccpp.baseline:dfs_walk"],
        "converted_svg_to_pdf_png": converted,
    }
    (out_root / "pipeline_environment.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")

    print(
        f"Pipeline finished in {out_root}: "
        f"{len(list(svg_dir.glob('*.svg')))} SVGs ({converted} converted to PDF/PNG), "
        f"5 LaTeX tables, {len(exact_merged)} exact cases, {len(slope_rows)} scaling fits."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
