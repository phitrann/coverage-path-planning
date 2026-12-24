"""Render a log-scale dumbbell chart comparing Exact A* vs Dijkstra expanded states."""

from __future__ import annotations

import argparse
import csv
from html import escape
from math import ceil, log10
from pathlib import Path

from .plot_paths import vn

ASTAR, DIJKSTRA = "#0F766E", "#64748B"


def render_exact_svg(exact_csv: Path) -> str:
    with exact_csv.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    if not rows:
        raise ValueError("No exact ablation rows found")

    counts = [(int(r["exact_expanded"]), int(r["dijkstra_expanded"]) if r.get("dijkstra_expanded") else None) for r in rows]
    x_max = max(2, ceil(log10(max(max(a, d or 1) for a, d in counts) * 1.4)))
    left, right, top, step = 122, 408, 24, 17
    bottom = top + step * len(rows)
    width, height = 470, bottom + 36

    def px(value: float) -> float:
        return left + log10(max(1.0, value)) / x_max * (right - left)

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img">',
        '<rect width="100%" height="100%" fill="white"/>',
        '<g font-family="sans-serif" fill="#1E293B" font-size="9.5">',
        f'<circle cx="{left + 4}" cy="9" r="3.6" fill="{ASTAR}"/><text x="{left + 12}" y="12.5">Exact A*</text>',
        f'<circle cx="{left + 74}" cy="9" r="3.2" fill="white" stroke="{DIJKSTRA}" stroke-width="1.5"/>'
        f'<text x="{left + 82}" y="12.5">Dijkstra (h ≡ 0)</text>',
        f'<text x="{width - 4}" y="12.5" text-anchor="end">Giảm</text>',
    ]
    for exponent in range(x_max + 1):
        x = px(10**exponent)
        parts.append(f'<path d="M {x:.2f} {top} V {bottom}" stroke="#E2E8F0" stroke-width="0.6"/>')
        parts.append(f'<text x="{x:.2f}" y="{bottom + 13}" text-anchor="middle">{vn(10**exponent)}</text>')
    parts.append(f'<path d="M {left} {top} V {bottom} H {right}" stroke="#334155" fill="none"/>')
    parts.append(f'<text x="{(left + right) / 2}" y="{bottom + 29}" text-anchor="middle">Số trạng thái mở rộng (thang log)</text>')

    for index, (row, (astar, dijkstra)) in enumerate(zip(rows, counts)):
        y = top + step * (index + 0.5)
        name = f'{escape(row["case"])} (N = {row["reachable_cells"]})'
        parts.append(f'<text x="{left - 6}" y="{y + 3.3:.2f}" text-anchor="end">{name}</text>')
        if dijkstra is not None:
            parts.append(f'<path d="M {px(astar):.2f} {y:.2f} H {px(dijkstra):.2f}" stroke="#CBD5E1" stroke-width="2.4"/>')
            parts.append(f'<circle cx="{px(dijkstra):.2f}" cy="{y:.2f}" r="3.2" fill="white" stroke="{DIJKSTRA}" stroke-width="1.5"/>')
            parts.append(f'<text x="{px(dijkstra) + 7:.2f}" y="{y + 3.3:.2f}" fill="#475569">{vn(dijkstra)}</text>')
            ratio = f"{dijkstra / astar:.1f}×".replace(".", ",")
            parts.append(f'<text x="{width - 4}" y="{y + 3.3:.2f}" text-anchor="end" font-weight="700">{ratio}</text>')
        parts.append(f'<circle cx="{px(astar):.2f}" cy="{y:.2f}" r="3.6" fill="{ASTAR}"/>')
        parts.append(f'<text x="{px(astar) - 7:.2f}" y="{y + 3.3:.2f}" text-anchor="end" fill="{ASTAR}">{vn(astar)}</text>')
    return "\n".join([*parts, "</g>", "</svg>"])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exact_csv", type=Path)
    parser.add_argument("output_svg", type=Path)
    args = parser.parse_args()
    args.output_svg.parent.mkdir(parents=True, exist_ok=True)
    args.output_svg.write_text(render_exact_svg(args.exact_csv), encoding="utf-8")


if __name__ == "__main__":
    main()
