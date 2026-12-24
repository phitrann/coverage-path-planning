"""Sinh report/tables/*.tex và chép hình từ kết quả đã chạy. Chạy ở thư mục gốc: python3 -m report.make_tables

Cần có sẵn: out/final (ccpp.pipeline) và out/t10/<biến thể> (lệnh ở mục Ablation của README).
"""
import shutil
from pathlib import Path
from statistics import median

from ccpp.analyze import DEFAULT_LAMBDAS, compute_sensitivity, load_summary
from ccpp.cases import load_cases
from ccpp.exact import solve_exact
from ccpp.stats import wilcoxon_signed_rank

FINAL, T10, HERE = Path("out/final"), Path("out/t10"), Path(__file__).parent
PLANNERS = ("STC", "Wavefront", "BA*")
VARIANTS = ("dfs", "dfs_x1", "dfs_x5", "dfs_x20", "line", "line_x5", "line_x20")
FAMILIES = ("room", "maze")
SIZES = ("32", "64", "128")
EXACT_REPEATS = 21


def num(x: float, digits: int = 0) -> str:
    return f"{x:,.{digits}f}".translate(str.maketrans(",.", ".,")).replace("-", "$-$")


def pvalue(p: float) -> str:
    return r"$<0{,}001$" if p < 0.001 else num(p, 3)


def table(name: str, caption: str, spec: str, header: list[str], body: list[str]) -> None:
    lines = [r"\begin{table}[htbp]", r"\centering", rf"\caption{{{caption}}}", rf"\label{{tab:{name}}}", r"\footnotesize",
             rf"\begin{{tabular}}{{{spec}}}", r"\toprule", *header, r"\midrule", *body, r"\bottomrule",
             r"\end{tabular}", r"\end{table}", ""]
    (HERE / "tables" / f"{name}.tex").write_text("\n".join(lines), encoding="utf-8")


def load(path: Path) -> dict[tuple[str, str], dict]:
    return {(r["planner"], r["case"]): r for r in load_summary(path)}


def paired(rows, a: str, b: str, family: str, metric: str):
    cases = [c for p, c in rows if p == a and rows[a, c]["family"] == family]
    return ([float(rows[a, c][metric]) for c in cases], [float(rows[b, c][metric]) for c in cases])


def exact_ablation() -> None:
    """Đo lại Exact A* và Dijkstra tại chỗ: mỗi ca chỉ mất vài mili-giây hoặc ít hơn nên cần median của nhiều lần đo."""
    body = []
    for case in sorted(load_cases(Path("manifests/tiny_exact.json")), key=lambda c: len(c.grid.reachable(c.start))):
        runs = {m: [solve_exact(case.grid, case.start, method=m) for _ in range(EXACT_REPEATS)] for m in ("astar", "dijkstra")}
        (astar, dijkstra), ms = (runs[m][0] for m in runs), [median(r.runtime_ms for r in runs[m]) for m in runs]
        assert astar.cost == dijkstra.cost
        cells = [str(len(case.grid.reachable(case.start))), str(astar.cost), str(astar.expanded),
                 f"{dijkstra.expanded:,}".replace(",", "."), num(dijkstra.expanded / astar.expanded, 1) + r"$\times$",
                 *(num(t, 2) if t >= 0.01 else "$<$0,01" for t in ms)]
        body.append(rf"\texttt{{{case.name}}} & " + " & ".join(cells) + r" \\")
    table("exact_ablation", r"Đối chứng Exact A* và Dijkstra ($h \equiv 0$) trên \texttt{tiny\_exact.json} với $\lambda = 1$. "
          rf"Thời gian là median của {EXACT_REPEATS} lần đo.", "l r r r r r r r",
          [r"\textbf{Bản đồ} & $N$ & $J_1^*$ & \textbf{Node A*} & \textbf{Node Dijk.} & \textbf{Giảm node} "
           r"& \textbf{A* (ms)} & \textbf{Dijk. (ms)} \\"], body)


def main() -> None:
    (HERE / "tables").mkdir(exist_ok=True)
    for name in ("main_benchmark", "unrefined", "partial_block", "exact_gap"):
        shutil.copy(FINAL / "latex_tables" / f"tab_{name}.tex", HERE / "tables" / f"{name}.tex")
    for name in ("runtime_loglog", "path_room-32-01", "path_raw-8room-32", "exact_expansions"):
        shutil.copy(FINAL / "figs_pdf" / f"{name}.pdf", HERE / "figs")
    exact_ablation()

    report, raw = load(FINAL / "report" / "summary.csv"), load(FINAL / "unrefined" / "summary.csv")
    body = []
    for family in FAMILIES:
        for size in SIZES:
            cases = [c for p, c in report if p == "STC" and report[p, c]["family"] == family and report[p, c]["height"] == size]
            cells = [num(median(float(report[p, c][m]) for c in cases)) for m in ("median_steps", "median_turns_90") for p in PLANNERS]
            body.append(rf"\texttt{{{family}}} & ${size}\times{size}$ & " + " & ".join(cells) + r" \\")
    names = " & ".join(PLANNERS)
    table("resolution", r"Median độ dài và số lượt quay theo từng độ phân giải (5 bản đồ mỗi dòng).", "l l r r r r r r",
          [r"& & \multicolumn{3}{c}{\textbf{Độ dài $L$}} & \multicolumn{3}{c}{\textbf{Số lượt quay $T_{90}$}} \\",
           rf"\textbf{{Họ}} & \textbf{{Kích thước}} & {names} & {names} \\"], body)

    body = []
    for label, rows, pairs in (("Chính", report, (("BA*", "STC"), ("BA*", "Wavefront"), ("STC", "Wavefront"))),
                               ("Không tinh chỉnh", raw, (("BA*", "Wavefront"),))):
        for family in FAMILIES:
            for a, b in pairs:
                cells = []
                for metric in ("median_steps", "median_turns_90", "median_completion_time_s"):
                    x, y = paired(rows, a, b, family, metric)
                    result = wilcoxon_signed_rank(x, y)
                    cells += [num(result.median_diff), pvalue(result.p_value)]
                body.append(rf"{label} & \texttt{{{family}}} & {a} $-$ {b} & " + " & ".join(cells) + r" \\")
    table("wilcoxon_family", r"Chênh lệch từng cặp trên cùng bản đồ: median của hiệu ($\Delta$) và $p$-value Wilcoxon hai phía, "
          r"$n=15$ mỗi dòng. $\Delta<0$ nghĩa là thuật toán đứng trước tốt hơn.", "l l l r r r r r r",
          [r"& & & \multicolumn{2}{c}{\textbf{$L$}} & \multicolumn{2}{c}{\textbf{$T_{90}$}} & \multicolumn{2}{c}{\textbf{$T_{\text{exec}}$ (s)}} \\",
           r"\textbf{Tập} & \textbf{Họ} & \textbf{Cặp} & $\Delta$ & $p$ & $\Delta$ & $p$ & $\Delta$ & $p$ \\"], body)

    body = []
    for family in FAMILIES:
        rows, _ = compute_sensitivity([r for r in report.values() if r["family"] == family])
        cost = {(r["planner"], r["lambda"]): r["mean_cost"] for r in rows}
        for planner in PLANNERS:
            cells = [rf"\textbf{{{num(cost[planner, lam])}}}" if cost[planner, lam] == min(cost[p, lam] for p in PLANNERS)
                     else num(cost[planner, lam]) for lam in DEFAULT_LAMBDAS]
            body.append(rf"\texttt{{{family}}} & {planner} & " + " & ".join(cells) + r" \\")
    body.insert(len(PLANNERS), r"\midrule")
    table("sensitivity", r"Chi phí trung bình $J_\lambda = L + \lambda T_{90}$ theo trọng số quay (15 bản đồ mỗi họ). "
          r"Số in đậm là chi phí thấp nhất của họ tại mỗi $\lambda$.", "l l" + " r" * len(DEFAULT_LAMBDAS),
          [r"\textbf{Họ} & \textbf{Thuật toán} & " + " & ".join(rf"$\lambda={f'{lam:g}'.replace('.', '{,}')}$" for lam in DEFAULT_LAMBDAS) + r" \\"], body)

    turns = {}
    for variant in VARIANTS:
        for row in load_summary(T10 / variant / "summary.csv"):
            turns[variant, row["case"]] = (float(row["median_turns_90"]), row["family"], row["height"])
    body = []
    for family in FAMILIES:
        for size in SIZES:
            cells = [num(median(t for (v, _), (t, f, h) in turns.items() if (v, f, h) == (variant, family, size))) for variant in VARIANTS]
            body.append(rf"\texttt{{{family}}} & ${size}\times{size}$ & " + " & ".join(cells) + r" \\")
    cases = [c for v, c in turns if v == "dfs"]
    base = [turns["dfs", c][0] for c in cases]
    wins, ps = ["---"], ["---"]
    for variant in VARIANTS[1:]:
        values = [turns[variant, c][0] for c in cases]
        wins.append("/".join(str(sum(test(x, y) for x, y in zip(values, base))) for test in (float.__lt__, float.__eq__, float.__gt__)))
        ps.append(pvalue(wilcoxon_signed_rank(values, base).p_value))
    body += [r"\midrule", r"\multicolumn{2}{l}{Ít hơn/bằng/nhiều hơn DFS} & " + " & ".join(wins) + r" \\",
             r"\multicolumn{2}{l}{$p$-value so với DFS} & " + " & ".join(ps) + r" \\"]
    table("tree_exchange", r"Median số lượt quay $T_{90}$ theo cây khung ban đầu và ngân sách đổi cạnh. $\times K$ là $K$ lần thử "
          r"trên mỗi siêu ô; biến thể có đổi cạnh chạy 30 seed mỗi bản đồ.", "l l r r r r r r r",
          [r"& & \multicolumn{4}{c}{\textbf{Cây DFS}} & \multicolumn{3}{c}{\textbf{Cây thẳng}} \\",
           r"\textbf{Họ} & \textbf{Kích thước} & gốc & $\times1$ & $\times5$ & $\times20$ & gốc & $\times5$ & $\times20$ \\"], body)


if __name__ == "__main__":
    main()
