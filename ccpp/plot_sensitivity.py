"""Render J(lambda) = L + lambda * T_90 sensitivity curves and crossover thresholds as SVG."""

from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from html import escape
from pathlib import Path

COLORS = ("#155C79", "#B6572D", "#467850", "#785F96", "#91525A")


def render_sensitivity_svg(
    sensitivity_csv: Path,
    crossovers_csv: Path | None = None,
    title: str = "Phân tích độ nhạy theo trọng số quay λ (J = L + λ·T₉₀)",
) -> str:
    series: dict[str, list[tuple[float, float]]] = defaultdict(list)
    with sensitivity_csv.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            series[row["planner"]].append((float(row["lambda"]), float(row["mean_cost"])))
    if not series:
        raise ValueError("No sensitivity rows found")

    for pts in series.values():
        pts.sort(key=lambda item: item[0])

    crossovers: list[tuple[float, str]] = []
    if crossovers_csv is not None and crossovers_csv.exists():
        with crossovers_csv.open(newline="", encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                lam_star = float(row["crossover_lambda"])
                label = f"λ*={lam_star:.2f} ({row['planner_a']}↔{row['planner_b']})"
                crossovers.append((lam_star, label))

    all_x = [x for pts in series.values() for x, _ in pts]
    all_y = [y for pts in series.values() for _, y in pts]
    x_min, x_max = min(all_x), max(all_x)
    if x_max == x_min:
        x_max = x_min + 1.0
    y_min = 0.0
    y_max = max(all_y) * 1.12 if max(all_y) > 0 else 1.0

    left, right, top, bottom = 92, 650, 68, 410
    width, height = 940, 480

    def px(val: float) -> float:
        return left + (val - x_min) / (x_max - x_min) * (right - left)

    def py(val: float) -> float:
        return bottom - (val - y_min) / (y_max - y_min) * (bottom - top)

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img">',
        '<rect width="100%" height="100%" fill="white"/>',
        '<g font-family="sans-serif" fill="#253741" font-size="12">',
        f'<text x="{left}" y="34" font-size="18" font-weight="700">{escape(title)}</text>',
    ]

    # Horizontal grid
    for step in range(6):
        val = y_min + (y_max - y_min) * step / 5.0
        y = py(val)
        parts.append(f'<path d="M {left} {y:.2f} H {right}" stroke="#E2E8F0"/>')
        parts.append(f'<text x="{left - 10}" y="{y + 4:.2f}" text-anchor="end">{val:,.0f}</text>')

    # X ticks at distinct lambdas
    for lam in sorted(set(all_x)):
        x = px(lam)
        parts.append(f'<path d="M {x:.2f} {top} V {bottom}" stroke="#EEF2F6"/>')
        parts.append(f'<text x="{x:.2f}" y="{bottom + 20}" text-anchor="middle">{lam:g}</text>')

    parts.append(f'<path d="M {left} {top} V {bottom} H {right}" stroke="#354C58" fill="none" stroke-width="1.2"/>')
    parts.append(f'<text x="{(left + right) / 2:.1f}" y="{bottom + 48}" text-anchor="middle">Trọng số quay λ</text>')
    parts.append(
        f'<text x="26" y="{(top + bottom) / 2:.1f}" text-anchor="middle" '
        f'transform="rotate(-90 26 {(top + bottom) / 2:.1f})">Chi phí trung bình J(λ)</text>'
    )

    # Crossover vertical markers
    for idx, (lam_star, label) in enumerate(crossovers):
        if x_min <= lam_star <= x_max:
            cx = px(lam_star)
            parts.append(
                f'<line x1="{cx:.2f}" y1="{top}" x2="{cx:.2f}" y2="{bottom}" '
                f'stroke="#DC2626" stroke-width="1.4" stroke-dasharray="4 3"/>'
            )
            parts.append(
                f'<text x="{cx + 5:.2f}" y="{top + 16 + 16 * idx}" font-size="11" fill="#B91C1C">{escape(label)}</text>'
            )

    # Planner lines and legend
    for idx, (planner, pts) in enumerate(sorted(series.items())):
        color = COLORS[idx % len(COLORS)]
        poly = " ".join(f"{px(x):.2f},{py(y):.2f}" for x, y in pts)
        parts.append(
            f'<polyline points="{poly}" fill="none" stroke="{color}" stroke-width="2.4" stroke-linejoin="round"/>'
        )
        for x, y in pts:
            parts.append(
                f'<circle cx="{px(x):.2f}" cy="{py(y):.2f}" r="4.2" fill="{color}" stroke="white" stroke-width="1">'
                f'<title>{escape(planner)} (λ={x:g}): J={y:.2f}</title></circle>'
            )
        ly = top + 18 + 26 * idx
        parts.append(f'<line x1="{right + 22}" y1="{ly - 4}" x2="{right + 44}" y2="{ly - 4}" stroke="{color}" stroke-width="2.6"/>')
        parts.append(f'<circle cx="{right + 33}" cy="{ly - 4}" r="3.8" fill="{color}"/>')
        parts.append(f'<text x="{right + 52}" y="{ly}">{escape(planner)}</text>')

    parts.extend(["</g>", "</svg>"])
    return "\n".join(parts)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sensitivity_csv", type=Path)
    parser.add_argument("output_svg", type=Path)
    parser.add_argument("--crossovers", type=Path, default=None)
    parser.add_argument("--title", default="Phân tích độ nhạy theo trọng số quay λ (J = L + λ·T₉₀)")
    args = parser.parse_args()
    svg = render_sensitivity_svg(args.sensitivity_csv, args.crossovers, args.title)
    args.output_svg.parent.mkdir(parents=True, exist_ok=True)
    args.output_svg.write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    main()
