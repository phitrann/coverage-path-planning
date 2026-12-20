"""Render per-case runtime medians on logarithmic axes with fitted OLS log-log slopes."""

from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from html import escape
from math import ceil, floor, log10
from pathlib import Path

from .stats import log_log_slope

COLORS = ("#155C79", "#B6572D", "#467850", "#785F96", "#91525A", "#2A7B6F")


def chart(input_path: Path, title: str) -> str:
    groups: dict[tuple[str, str], list[tuple[int, float, str]]] = defaultdict(list)
    with input_path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            runtime = row["median_runtime_ms"]
            if row["complete"] == row["trials"] and runtime and float(runtime) > 0:
                key = (row["planner"], row["family"])
                groups[key].append((int(row["reachable_cells"]), float(runtime), row["case"]))
    if not groups:
        raise ValueError("No runnable cases completed all trials")

    points = [point for group in groups.values() for point in group]
    x_min = floor(log10(min(point[0] for point in points)))
    x_max = max(x_min + 1, ceil(log10(max(point[0] for point in points))))
    y_min = floor(log10(min(point[1] for point in points)))
    y_max = max(y_min + 1, ceil(log10(max(point[1] for point in points))))
    left, right, top, bottom = 95, 620, 66, max(410, 110 + 26 * len(groups))
    width, height = 980, bottom + 76

    def x_position(value: float) -> float:
        return left + (log10(value) - x_min) / (x_max - x_min) * (right - left)

    def y_position(value: float) -> float:
        return bottom - (log10(value) - y_min) / (y_max - y_min) * (bottom - top)

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img">',
        '<rect width="100%" height="100%" fill="white"/>',
        '<g font-family="sans-serif" fill="#253741" font-size="12">',
        f'<text x="{left}" y="34" font-size="19" font-weight="700">{escape(title)}</text>',
    ]
    for exponent in range(x_min, x_max + 1):
        value = 10**exponent
        x = x_position(value)
        parts.append(f'<path d="M {x:.2f} {top} V {bottom}" stroke="#DBE4E9"/>')
        parts.append(f'<text x="{x:.2f}" y="{bottom + 22}" text-anchor="middle">{value:g}</text>')
    for exponent in range(y_min, y_max + 1):
        value = 10**exponent
        y = y_position(value)
        parts.append(f'<path d="M {left} {y:.2f} H {right}" stroke="#DBE4E9"/>')
        parts.append(f'<text x="{left - 10}" y="{y + 4:.2f}" text-anchor="end">{value:g}</text>')
    parts.append(f'<path d="M {left} {top} V {bottom} H {right}" stroke="#354C58" fill="none"/>')
    parts.append(
        f'<text x="{(left + right) / 2}" y="{bottom + 50}" text-anchor="middle">Số ô tới được (N)</text>'
    )
    parts.append(
        f'<text x="29" y="{(top + bottom) / 2}" text-anchor="middle" '
        f'transform="rotate(-90 29 {(top + bottom) / 2})">Median runtime (ms)</text>'
    )

    for index, ((planner, family), rows) in enumerate(sorted(groups.items())):
        color = COLORS[index % len(COLORS)]
        fit = log_log_slope([r[0] for r in rows], [r[1] for r in rows])
        legend_y = top + 14 + 26 * index
        parts.append(f'<circle cx="{right + 24}" cy="{legend_y - 4}" r="4.5" fill="{color}"/>')
        label = f"{planner} / {family}"
        if fit is not None:
            label += f" (b={fit.slope:.2f}, R²={fit.r_squared:.2f})"
            xs_sorted = sorted(r[0] for r in rows)
            x0_val, x1_val = xs_sorted[0], xs_sorted[-1]
            if x1_val > x0_val:
                y0_val = 10 ** (fit.intercept + fit.slope * log10(x0_val))
                y1_val = 10 ** (fit.intercept + fit.slope * log10(x1_val))
                y0_clamped = min(max(y0_val, 10**y_min), 10**y_max)
                y1_clamped = min(max(y1_val, 10**y_min), 10**y_max)
                parts.append(
                    f'<line x1="{x_position(x0_val):.2f}" y1="{y_position(y0_clamped):.2f}" '
                    f'x2="{x_position(x1_val):.2f}" y2="{y_position(y1_clamped):.2f}" '
                    f'stroke="{color}" stroke-width="1.6" stroke-dasharray="5 4" opacity="0.75"/>'
                )
        parts.append(f'<text x="{right + 36}" y="{legend_y}">{escape(label)}</text>')
        for cells, runtime, name in rows:
            parts.append(
                f'<circle cx="{x_position(cells):.3f}" cy="{y_position(runtime):.3f}" '
                f'r="4.2" fill="{color}" stroke="white" stroke-width="0.8">'
                f'<title>{escape(name)}: {cells} ô, {runtime:.3g} ms</title></circle>'
            )
    parts.extend(["</g>", "</svg>"])
    return "\n".join(parts)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("summary", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--title", default="Runtime theo kích thước vùng phủ (log–log)")
    args = parser.parse_args()
    args.output.write_text(chart(args.summary, args.title), encoding="utf-8")


if __name__ == "__main__":
    main()
