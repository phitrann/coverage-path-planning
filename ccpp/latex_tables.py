"""Generate publication-ready Vietnamese booktabs LaTeX tables directly from benchmark CSVs."""

from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from pathlib import Path
from statistics import median

from .analyze import common_complete_cases
from .stats import iqr


def _tex(text: str) -> str:
    return (
        text.replace("\\", r"\textbackslash{}")
        .replace("_", r"\_")
        .replace("%", r"\%")
        .replace("&", r"\&")
    )


ORDER = ("room", "maze", "STC", "Wavefront", "BA*")


def _ordered(names) -> list[str]:
    """Same row/column order in every table; unknown names go last, alphabetically."""
    return sorted(set(names), key=lambda n: (ORDER.index(n) if n in ORDER else len(ORDER), n))


def _fmt_num(val: float | None, decimals: int = 1) -> str:
    if val is None:
        return "---"
    return f"{val:,.{decimals}f}".translate(str.maketrans(",.", ".,"))


def _fmt_med_iqr(values: list[float], decimals: int = 1) -> str:
    if not values:
        return "---"
    m = float(median(values))
    q = iqr(values)
    return f"{_fmt_num(m, decimals)}\\,$\\pm$\\,{_fmt_num(q, decimals)}"


def _read_csv(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def render_main_benchmark_table(
    summary_csv: Path,
    caption: str = r"Tổng hợp 6 metric CCPP (median $\pm$ IQR trên tập ca phủ đủ $100\%$ chung) và bộ nhớ đỉnh. Cov là độ phủ (\%).",
    label: str = "tab:main-benchmark-auto",
) -> str:
    """Planners that never reach full coverage in a family show only their coverage there."""
    rows = _read_csv(summary_csv)
    if not rows:
        return "% No summary rows available.\n"
    planners = _ordered(r["planner"] for r in rows)
    families = _ordered(r["family"] for r in rows)
    lookup = {(r["case"], r["planner"]): r for r in rows}

    lines = [
        r"\begin{table}[htbp]",
        r"\centering",
        f"\\caption{{{caption}}}",
        f"\\label{{{label}}}",
        r"\footnotesize",
        r"\setlength{\tabcolsep}{2.5pt}",
        r"\begin{tabular}{@{}l l c c r r r r r r@{}}",
        r"\toprule",
        r"\textbf{Họ} & \textbf{Thuật toán} & \textbf{Đủ} & \textbf{Cov} & \textbf{$L$} & \textbf{$T_{90}$} & \textbf{Ov (\%)} & \textbf{$T_{\text{exec}}$ (s)} & \textbf{Time (ms)} & \textbf{Mem (KB)} \\",
        r"\midrule",
    ]

    for fam_idx, fam in enumerate(families):
        fam_rows = [r for r in rows if r["family"] == fam]
        able = [p for p in planners if any(r["planner"] == p and r["complete"] == r["trials"] for r in fam_rows)]
        common = set(common_complete_cases(fam_rows, able))
        for planner in planners:
            p_rows = [r for r in fam_rows if r["planner"] == planner]
            total = len(p_rows)
            n_comp = sum(1 for r in p_rows if r["complete"] == r["trials"] and int(r["trials"]) > 0)
            covs = [float(r["median_coverage_pct"]) for r in p_rows if r.get("median_coverage_pct")]
            c_rows = [lookup[(c, planner)] for c in common if planner in able]

            steps = [float(r["median_steps"]) for r in c_rows if r.get("median_steps")]
            turns = [float(r["median_turns_90"]) for r in c_rows if r.get("median_turns_90")]
            ov = [float(r["median_overlap_pct"]) for r in c_rows if r.get("median_overlap_pct")]
            texec = [float(r["median_completion_time_s"]) for r in c_rows if r.get("median_completion_time_s")]
            rt = [float(r["median_runtime_ms"]) for r in c_rows if r.get("median_runtime_ms")]
            mem = [float(r["peak_memory_kb"]) for r in c_rows if r.get("peak_memory_kb")]

            lines.append(
                f"\\texttt{{{_tex(fam)}}} & {_tex(planner)} & {n_comp}/{total} & "
                f"{_fmt_num(float(median(covs)) if covs else None, 1)} & "
                f"{_fmt_med_iqr(steps, 0)} & {_fmt_med_iqr(turns, 0)} & "
                f"{_fmt_med_iqr(ov, 1)} & {_fmt_med_iqr(texec, 0)} & "
                f"{_fmt_med_iqr(rt, 1)} & {_fmt_med_iqr(mem, 0)} \\\\"
            )
        if fam_idx < len(families) - 1:
            lines.append(r"\midrule")

    lines.extend([r"\bottomrule", r"\end{tabular}", r"\end{table}", ""])
    return "\n".join(lines)


def render_wilcoxon_table(wilcoxon_csv: Path) -> str:
    rows = _read_csv(wilcoxon_csv)
    if not rows:
        return "% No pairwise Wilcoxon comparisons available (requires >= 2 planners).\n"
    metric_labels = {
        "median_turns_90": r"Số lần quay $T_{90}$",
        "median_steps": r"Độ dài $L$",
        "median_completion_time_s": r"Thời gian $T_{\text{exec}}$ (s)",
        "median_energy_j": r"Năng lượng $E$ (J)",
        "median_overlap_pct": r"Overlap (\%)",
        "median_runtime_ms": r"Runtime (ms)",
        "peak_memory_kb": r"Peak memory (KB)",
    }
    lines = [
        r"\begin{table}[htbp]",
        r"\centering",
        r"\caption{Kiểm định phi tham số Wilcoxon signed-rank hai phía trên tập ca phủ đủ $100\%$ chung.}",
        r"\label{tab:wilcoxon-auto}",
        r"\footnotesize",
        r"\begin{tabular}{l l r r r r r r}",
        r"\toprule",
        r"\textbf{Cặp thuật toán (A vs B)} & \textbf{Chỉ số} & $n$ & \textbf{Med A} & \textbf{Med B} & $W$ & $p$-value & $r$ \\",
        r"\midrule",
    ]
    for r in rows:
        pair = f"{_tex(r['planner_a'])} vs {_tex(r['planner_b'])}"
        mlabel = metric_labels.get(r["metric"], _tex(r["metric"]))
        pval = float(r["p_value"])
        p_str = f"{pval:.4f}".replace(".", ",") if pval >= 1e-4 else r"$<0{,}0001$"
        lines.append(
            f"{pair} & {mlabel} & {r['common_complete_cases']} & "
            f"{_fmt_num(float(r['median_a']), 2)} & {_fmt_num(float(r['median_b']), 2)} & "
            f"{_fmt_num(float(r['w_statistic']), 1)} & {p_str} & {_fmt_num(float(r['effect_size_r']), 2)} \\\\"
        )
    lines.extend([r"\bottomrule", r"\end{tabular}", r"\end{table}", ""])
    return "\n".join(lines)


def render_partial_block_table(summary_csv: Path) -> str:
    rows = _read_csv(summary_csv)
    if not rows:
        return "% No partial-block rows available.\n"
    planners = _ordered(r["planner"] for r in rows)
    cases: list[tuple[str, str]] = []
    seen = set()
    lookup: dict[tuple[str, str], dict] = {}
    for r in rows:
        lookup[(r["case"], r["planner"])] = r
        if r["case"] not in seen:
            seen.add(r["case"])
            cases.append((r["case"], r["reachable_cells"]))

    col_spec = "l r " + "r " * len(planners)
    header = " & ".join(f"\\textbf{{{_tex(p)} (\\%)}}" for p in planners)
    lines = [
        r"\begin{table}[htbp]",
        r"\centering",
        r"\caption{Độ phủ (\emph{Coverage \%}) trên 6 bản đồ MovingAI cắt thô (\texttt{partial\_block.json}).}",
        r"\label{tab:partial-block-auto}",
        r"\footnotesize",
        f"\\begin{{tabular}}{{{col_spec.strip()}}}",
        r"\toprule",
        f"\\textbf{{Bản đồ}} & $N$ & {header} \\\\",
        r"\midrule",
    ]
    for case_name, n_cells in cases:
        vals = []
        for p in planners:
            rec = lookup.get((case_name, p))
            cov = float(rec["median_coverage_pct"]) if (rec and rec.get("median_coverage_pct")) else None
            vals.append(_fmt_num(cov, 1))
        lines.append(f"\\texttt{{{_tex(case_name)}}} & {_fmt_num(float(n_cells), 0)} & " + " & ".join(vals) + r" \\")
    lines.extend([r"\bottomrule", r"\end{tabular}", r"\end{table}", ""])
    return "\n".join(lines)


def render_exact_gap_table(summary_csv: Path) -> str:
    rows = _read_csv(summary_csv)
    if not rows:
        return "% No tiny_exact summary rows available.\n"
    planners = _ordered(r["planner"] for r in rows)
    cases: list[tuple[str, str, str]] = []
    seen = set()
    lookup: dict[tuple[str, str], dict] = {}
    for r in rows:
        lookup[(r["case"], r["planner"])] = r
        if r["case"] not in seen:
            seen.add(r["case"])
            cases.append((r["case"], r["reachable_cells"], r.get("optimal_cost", "")))

    col_spec = "l r r " + "r " * len(planners)
    header = " & ".join(f"\\textbf{{{_tex(p)} gap (\\%)}}" for p in planners)
    lines = [
        r"\begin{table}[htbp]",
        r"\centering",
        r"\caption{Optimality gap (\%) so với nghiệm tối ưu $J_1^*$ của Exact A* trên \texttt{tiny\_exact.json}.}",
        r"\label{tab:exact-gap-auto}",
        r"\footnotesize",
        f"\\begin{{tabular}}{{{col_spec.strip()}}}",
        r"\toprule",
        f"\\textbf{{Bản đồ}} & $N$ & $J_1^*$ & {header} \\\\",
        r"\midrule",
    ]
    for case_name, n_cells, opt in cases:
        vals = []
        for p in planners:
            rec = lookup.get((case_name, p))
            if rec and rec.get("median_optimality_gap_pct"):
                vals.append(_fmt_num(float(rec["median_optimality_gap_pct"]), 1))
            elif rec and rec.get("median_coverage_pct"):
                vals.append(f"phủ {_fmt_num(float(rec['median_coverage_pct']), 1)}\\%")
            else:
                vals.append("---")
        lines.append(f"\\texttt{{{_tex(case_name)}}} & {n_cells} & {opt or '---'} & " + " & ".join(vals) + r" \\")
    lines.extend([r"\bottomrule", r"\end{tabular}", r"\end{table}", ""])
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report-summary", type=Path, required=True)
    parser.add_argument("--wilcoxon", type=Path, default=None)
    parser.add_argument("--partial-summary", type=Path, default=None)
    parser.add_argument("--tiny-summary", type=Path, default=None)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "tab_main_benchmark.tex").write_text(
        render_main_benchmark_table(args.report_summary), encoding="utf-8"
    )
    if args.wilcoxon is not None:
        (args.out / "tab_wilcoxon.tex").write_text(
            render_wilcoxon_table(args.wilcoxon), encoding="utf-8"
        )
    if args.partial_summary is not None:
        (args.out / "tab_partial_block.tex").write_text(
            render_partial_block_table(args.partial_summary), encoding="utf-8"
        )
    if args.tiny_summary is not None:
        (args.out / "tab_exact_gap.tex").write_text(
            render_exact_gap_table(args.tiny_summary), encoding="utf-8"
        )
    print(f"LaTeX tables written to {args.out}")


if __name__ == "__main__":
    main()
