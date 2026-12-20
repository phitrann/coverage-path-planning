"""Render log-scale grouped bar chart comparing Exact A* vs Dijkstra expanded states."""

from __future__ import annotations

import argparse
import csv
from html import escape
from math import ceil, log10
from pathlib import Path


def render_exact_svg(
    exact_csv: Path,
    title: str = "So sánh số trạng thái mở rộng: Exact A* vs Dijkstra (thang log)",
) -> str:
    rows: list[dict] = []
    with exact_csv.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            rows.append(row)
    if not rows:
        raise ValueError("No exact ablation rows found")

    max_val = max(
        max(int(r["exact_expanded"]), int(r["dijkstra_expanded"]) if r.get("dijkstra_expanded") else 1)
        for r in rows
    )
    y_max_exp = max(2, ceil(log10(max_val * 1.4)))

    left, top, bottom = 86, 72, 370
    group_w = 88
    right = left + max(560, group_w * len(rows) + 30)
    width, height = right + 40, bottom + 95

    def py(val: float) -> float:
        lv = log10(max(1.0, val))
        return bottom - (lv / y_max_exp) * (bottom - top)

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img">',
        '<rect width="100%" height="100%" fill="white"/>',
        '<g font-family="sans-serif" fill="#1E293B" font-size="12">',
        f'<text x="{left}" y="32" font-size="18" font-weight="700">{escape(title)}</text>',
        # Legend
        f'<rect x="{left}" y="44" width="14" height="10" fill="#0F766E" rx="2"/>',
        f'<text x="{left + 20}" y="53" font-size="11.5">Exact A* (admissible LB)</text>',
        f'<rect x="{left + 185}" y="44" width="14" height="10" fill="#CBD5E1" stroke="#64748B" rx="2"/>',
        f'<text x="{left + 205}" y="53" font-size="11.5">Dijkstra (h ≡ 0)</text>',
    ]

    for exp in range(0, y_max_exp + 1):
        val = 10**exp
        y = py(val)
        parts.append(f'<path d="M {left} {y:.2f} H {right}" stroke="#E2E8F0"/>')
        parts.append(f'<text x="{left - 10}" y="{y + 4:.2f}" text-anchor="end">{val:,}</text>')

    parts.append(f'<path d="M {left} {top} V {bottom} H {right}" stroke="#334155" fill="none" stroke-width="1.2"/>')
    parts.append(
        f'<text x="24" y="{(top + bottom) / 2:.1f}" text-anchor="middle" '
        f'transform="rotate(-90 24 {(top + bottom) / 2:.1f})">Số trạng thái mở rộng (log₁₀)</text>'
    )

    bar_w = 24
    for idx, row in enumerate(rows):
        cx = left + 44 + idx * group_w
        astar_exp = int(row["exact_expanded"])
        dijk_exp = int(row["dijkstra_expanded"]) if row.get("dijkstra_expanded") else None
        red = row.get("expansion_reduction_x")

        # Exact A* bar
        ay = py(astar_exp)
        parts.append(
            f'<rect x="{cx - bar_w - 2:.1f}" y="{ay:.2f}" width="{bar_w}" height="{bottom - ay:.2f}" '
            f'fill="#0F766E" rx="2"><title>{escape(row["case"])} A*: {astar_exp}</title></rect>'
        )
        parts.append(
            f'<text x="{cx - bar_w / 2 - 2:.1f}" y="{ay - 5:.2f}" text-anchor="middle" '
            f'font-size="10" font-weight="700" fill="#0F766E">{astar_exp}</text>'
        )

        # Dijkstra bar (when present)
        if dijk_exp is not None:
            dy = py(dijk_exp)
            parts.append(
                f'<rect x="{cx + 2:.1f}" y="{dy:.2f}" width="{bar_w}" height="{bottom - dy:.2f}" '
                f'fill="#CBD5E1" stroke="#64748B" rx="2"><title>{escape(row["case"])} Dijkstra: {dijk_exp}</title></rect>'
            )
            parts.append(
                f'<text x="{cx + bar_w / 2 + 2:.1f}" y="{dy - 5:.2f}" text-anchor="middle" '
                f'font-size="10" fill="#475569">{dijk_exp:,}</text>'
            )
            if red:
                badge_y = min(ay, dy) - 20
                parts.append(
                    f'<text x="{cx:.1f}" y="{max(top + 10, badge_y):.2f}" text-anchor="middle" '
                    f'font-size="10" font-weight="700" fill="#B45309">-{float(red):.1f}×</text>'
                )

        label = f"{row['case']}"
        sub = f"N={row['reachable_cells']}"
        parts.append(
            f'<text x="{cx:.1f}" y="{bottom + 18}" text-anchor="middle" font-size="10.5">{escape(label)}</text>'
        )
        parts.append(
            f'<text x="{cx:.1f}" y="{bottom + 33}" text-anchor="middle" font-size="10" fill="#64748B">{escape(sub)}</text>'
        )

    parts.extend(["</g>", "</svg>"])
    return "\n".join(parts)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exact_csv", type=Path)
    parser.add_argument("output_svg", type=Path)
    parser.add_argument("--title", default="So sánh số trạng thái mở rộng: Exact A* vs Dijkstra (thang log)")
    args = parser.parse_args()
    svg = render_exact_svg(args.exact_csv, args.title)
    args.output_svg.parent.mkdir(parents=True, exist_ok=True)
    args.output_svg.write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    main()
