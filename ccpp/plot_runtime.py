"""Render per-case runtime medians on logarithmic axes with fitted OLS log-log slopes."""

from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from html import escape
from math import log10
from pathlib import Path

from .plot_paths import planner_color, vn
from .stats import log_log_slope

FAMILIES = {"room": "Phòng", "maze": "Mê cung"}
# Hình dạng theo thuật toán, đặc/rỗng theo họ bản đồ: vẫn phân biệt được khi in đen trắng.
SHAPES = ("circle", "square", "triangle", "diamond")


def _marker(shape: str, x: float, y: float, color: str, hollow: bool) -> str:
    style = f'fill="{"white" if hollow else color}" stroke="{color if hollow else "white"}" stroke-width="{1.3 if hollow else 0.6}"'
    if shape == "circle":
        return f'<circle cx="{x:.2f}" cy="{y:.2f}" r="3" {style}/>'
    if shape == "square":
        return f'<rect x="{x - 2.7:.2f}" y="{y - 2.7:.2f}" width="5.4" height="5.4" {style}/>'
    if shape == "triangle":
        return f'<path d="M{x:.2f} {y - 3.6:.2f}L{x + 3.5:.2f} {y + 2.6:.2f}H{x - 3.5:.2f}Z" {style}/>'
    return f'<path d="M{x:.2f} {y - 3.8:.2f}L{x + 3.8:.2f} {y:.2f}L{x:.2f} {y + 3.8:.2f}L{x - 3.8:.2f} {y:.2f}Z" {style}/>'


def _ticks(low: float, high: float) -> list[float]:
    return [m * 10.0**e for e in range(-6, 10) for m in (1, 2, 5) if low <= log10(m * 10.0**e) <= high]


def chart(input_path: Path) -> str:
    groups: dict[tuple[str, str], list[tuple[int, float, str]]] = defaultdict(list)
    with input_path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            runtime = row["median_runtime_ms"]
            if row["complete"] == row["trials"] and runtime and float(runtime) > 0:
                groups[row["planner"], row["family"]].append((int(row["reachable_cells"]), float(runtime), row["case"]))
    if not groups:
        raise ValueError("No runnable cases completed all trials")

    points = [point for group in groups.values() for point in group]
    x_min, x_max = (f(log10(p[0]) for p in points) + d for f, d in ((min, -0.08), (max, 0.08)))
    y_min, y_max = (f(log10(p[1]) for p in points) + d for f, d in ((min, -0.12), (max, 0.12)))
    planners = list(dict.fromkeys(planner for planner, _ in groups))
    left, right, top = 42, 300, 8
    bottom = max(228, 20 + 14 * len(groups) + 22 * len(planners))
    width, height = 470, bottom + 38

    def x_position(value: float) -> float:
        return left + (log10(value) - x_min) / (x_max - x_min) * (right - left)

    def y_position(value: float) -> float:
        return bottom - (log10(value) - y_min) / (y_max - y_min) * (bottom - top)

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img">',
        '<rect width="100%" height="100%" fill="white"/>',
        '<g font-family="sans-serif" fill="#1E293B" font-size="10">',
    ]
    for value in _ticks(x_min, x_max):
        x = x_position(value)
        parts.append(f'<path d="M {x:.2f} {top} V {bottom}" stroke="#E2E8F0" stroke-width="0.6"/>')
        parts.append(f'<text x="{x:.2f}" y="{bottom + 14}" text-anchor="middle">{vn(value)}</text>')
    for value in _ticks(y_min, y_max):
        y = y_position(value)
        parts.append(f'<path d="M {left} {y:.2f} H {right}" stroke="#E2E8F0" stroke-width="0.6"/>')
        parts.append(f'<text x="{left - 6}" y="{y + 3.5:.2f}" text-anchor="end">{vn(value)}</text>')
    parts.append(f'<path d="M {left} {top} V {bottom} H {right}" stroke="#334155" fill="none"/>')
    parts.append(f'<text x="{(left + right) / 2}" y="{bottom + 31}" text-anchor="middle">Số ô tới được N</text>')
    middle = (top + bottom) / 2
    parts.append(f'<text x="11" y="{middle}" text-anchor="middle" transform="rotate(-90 11 {middle})">Median runtime (ms)</text>')

    legend_y, legend_x, dots = top + 12, right + 14, []
    for index, planner in enumerate(planners):
        color, shape = planner_color(planner, index), SHAPES[index % len(SHAPES)]
        parts.append(f'<text x="{legend_x}" y="{legend_y}" font-weight="700" fill="{color}">{escape(planner)}</text>')
        # Phòng trước, mê cung sau; họ lạ xếp cuối và cũng vẽ đặc.
        for family in sorted((f for p, f in groups if p == planner), key=lambda f: (f == "maze", f)):
            rows, hollow = groups[planner, family], family == "maze"
            legend_y += 14
            label = FAMILIES.get(family, family)
            fit = log_log_slope([r[0] for r in rows], [r[1] for r in rows])
            if fit is not None:
                label += f": b = {fit.slope:.2f}, R² = {fit.r_squared:.2f}".replace(".", ",")
                ends = [(x, 10 ** (fit.intercept + fit.slope * log10(x))) for x in (min(rows)[0], max(rows)[0])]
                (x0, y0), (x1, y1) = ((x_position(x), y_position(y)) for x, y in ends)
                parts.append(f'<line x1="{x0:.2f}" y1="{y0:.2f}" x2="{x1:.2f}" y2="{y1:.2f}" stroke="{color}" '
                             f'stroke-width="1.1" opacity="0.8"{" stroke-dasharray=" + chr(34) + "4 3" + chr(34) if hollow else ""}/>')
            parts.append(_marker(shape, legend_x + 4, legend_y - 3.5, color, hollow))
            parts.append(f'<text x="{legend_x + 12}" y="{legend_y}">{escape(label)}</text>')
            dots += [_marker(shape, x_position(cells), y_position(runtime), color, hollow) for cells, runtime, _ in rows]
        legend_y += 22
    return "\n".join([*parts, *dots, "</g>", "</svg>"])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("summary", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.write_text(chart(args.summary), encoding="utf-8")


if __name__ == "__main__":
    main()
