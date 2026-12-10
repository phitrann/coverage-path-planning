"""Render per-case runtime medians on logarithmic axes."""

import argparse
import csv
from collections import defaultdict
from html import escape
from math import ceil, floor, log10
from pathlib import Path

COLORS = ("#155C79", "#B6572D", "#467850", "#785F96", "#91525A")


def chart(input_path: Path, title: str) -> str:
    groups = defaultdict(list)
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
    left, right, top, bottom = 95, 630, 66, max(400, 100 + 22 * len(groups))
    width, height = 940, bottom + 72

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
        value = 10 ** exponent
        x = x_position(value)
        parts.append(f'<path d="M {x:.2f} {top} V {bottom}" stroke="#DBE4E9"/>')
        parts.append(f'<text x="{x:.2f}" y="{bottom + 22}" text-anchor="middle">{value:g}</text>')
    for exponent in range(y_min, y_max + 1):
        value = 10 ** exponent
        y = y_position(value)
        parts.append(f'<path d="M {left} {y:.2f} H {right}" stroke="#DBE4E9"/>')
        parts.append(f'<text x="{left - 10}" y="{y + 4:.2f}" text-anchor="end">{value:g}</text>')
    parts.append(f'<path d="M {left} {top} V {bottom} H {right}" stroke="#354C58" fill="none"/>')
    parts.append(f'<text x="{(left + right) / 2}" y="{bottom + 48}" text-anchor="middle">Số ô tới được</text>')
    parts.append(f'<text x="29" y="{(top + bottom) / 2}" text-anchor="middle" '
                 f'transform="rotate(-90 29 {(top + bottom) / 2})">Median runtime (ms)</text>')
    for index, ((planner, family), rows) in enumerate(sorted(groups.items())):
        color = COLORS[index % len(COLORS)]
        legend_y = top + 10 + 22 * index
        parts.append(f'<circle cx="{right + 28}" cy="{legend_y - 4}" r="4" fill="{color}"/>')
        parts.append(f'<text x="{right + 40}" y="{legend_y}">{escape(f"{planner} / {family}")}</text>')
        for cells, runtime, name in rows:
            parts.append(
                f'<circle cx="{x_position(cells):.3f}" cy="{y_position(runtime):.3f}" '
                f'r="4" fill="{color}"><title>{escape(name)}: {cells} ô, {runtime:.3g} ms</title></circle>'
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
