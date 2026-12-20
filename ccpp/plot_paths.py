"""Render side-by-side SVG path comparisons from paths.json exported by ccpp.run --save-paths."""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from html import escape
from pathlib import Path

from .grid import Grid

PANEL_COLORS = ("#0F766E", "#B45309", "#1D4ED8", "#7C3AED", "#BE123C")


def _render_panel(
    grid_rows: list[str],
    start: tuple[int, int],
    path: list[list[int]],
    title: str,
    subtitle: str,
    origin_x: float,
    origin_y: float,
    panel_size: float,
    stroke_color: str,
) -> list[str]:
    grid = Grid(tuple(grid_rows))
    reachable = grid.reachable(start)
    visited = {tuple(cell) for cell in path}
    visit_counts = Counter(tuple(cell) for cell in (path[:-1] if len(path) > 1 else path))

    cell_px = panel_size / max(grid.height, grid.width)
    draw_w = grid.width * cell_px
    draw_h = grid.height * cell_px
    ox = origin_x + (panel_size - draw_w) / 2.0
    oy = origin_y + 42.0 + (panel_size - draw_h) / 2.0

    parts = [
        f'<text x="{origin_x + panel_size / 2:.1f}" y="{origin_y + 18:.1f}" '
        f'text-anchor="middle" font-size="13" font-weight="700" fill="#1E293B">{escape(title)}</text>',
        f'<text x="{origin_x + panel_size / 2:.1f}" y="{origin_y + 34:.1f}" '
        f'text-anchor="middle" font-size="10.5" fill="#475569">{escape(subtitle)}</text>',
        f'<rect x="{ox:.2f}" y="{oy:.2f}" width="{draw_w:.2f}" height="{draw_h:.2f}" '
        f'fill="#F8FAFC" stroke="#94A3B8" stroke-width="1"/>',
    ]

    show_grid_lines = max(grid.height, grid.width) <= 32
    cell_stroke = ' stroke="#E2E8F0" stroke-width="0.5"' if show_grid_lines else ""

    for r in range(grid.height):
        for c in range(grid.width):
            x = ox + c * cell_px
            y = oy + r * cell_px
            tile = grid_rows[r][c]
            if tile == "#":
                parts.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{cell_px:.2f}" height="{cell_px:.2f}" fill="#334155"/>')
            elif (r, c) in reachable and (r, c) not in visited:
                # Missed reachable cell highlighted in soft coral
                parts.append(
                    f'<rect x="{x:.2f}" y="{y:.2f}" width="{cell_px:.2f}" height="{cell_px:.2f}" '
                    f'fill="#FCA5A5"{cell_stroke}/>'
                )
            elif visit_counts.get((r, c), 0) > 1:
                parts.append(
                    f'<rect x="{x:.2f}" y="{y:.2f}" width="{cell_px:.2f}" height="{cell_px:.2f}" '
                    f'fill="#FEF3C7"{cell_stroke}/>'
                )
            elif show_grid_lines:
                parts.append(
                    f'<rect x="{x:.2f}" y="{y:.2f}" width="{cell_px:.2f}" height="{cell_px:.2f}" '
                    f'fill="none"{cell_stroke}/>'
                )

    if len(path) >= 2:
        pts = " ".join(
            f"{ox + (c + 0.5) * cell_px:.2f},{oy + (r + 0.5) * cell_px:.2f}"
            for r, c in path
        )
        line_w = max(1.0, min(3.2, cell_px * 0.24))
        parts.append(
            f'<polyline points="{pts}" fill="none" stroke="{stroke_color}" '
            f'stroke-width="{line_w:.2f}" stroke-linecap="round" stroke-linejoin="round" opacity="0.88"/>'
        )

    sx = ox + (start[1] + 0.5) * cell_px
    sy = oy + (start[0] + 0.5) * cell_px
    r_dot = max(2.2, min(6.0, cell_px * 0.28))
    parts.append(
        f'<circle cx="{sx:.2f}" cy="{sy:.2f}" r="{r_dot:.2f}" fill="#DC2626" stroke="white" stroke-width="1"/>'
    )
    return parts


def render_case_svg(records: list[dict], panel_size: float = 240.0) -> str:
    if not records:
        raise ValueError("No path records found for the requested case")
    first = records[0]
    case_name = first["case"]
    grid_rows = first["grid"]
    start = tuple(first["start"])

    panels: list[tuple[str, str, list[list[int]], str]] = []
    for idx, rec in enumerate(records):
        cov = rec.get("coverage_pct")
        steps = rec.get("steps")
        turns = rec.get("turns_90")
        cost = rec.get("cost")
        sub = f"Cov {cov:.1f}% | L={steps} | T90={turns} | J={cost}" if cov is not None else rec.get("status", "")
        panels.append((rec["planner"], sub, rec["path"], PANEL_COLORS[idx % len(PANEL_COLORS)]))

    if first.get("optimal_path"):
        opt_path = first["optimal_path"]
        opt_steps = len(opt_path) - 1
        opt_cost = first.get("optimal_cost")
        panels.append(("Exact A* (Optimal)", f"Cov 100.0% | L={opt_steps} | J*={opt_cost}", opt_path, "#16A34A"))

    gap = 24.0
    margin_x = 24.0
    header_h = 54.0
    footer_h = 34.0
    width = margin_x * 2 + len(panels) * panel_size + max(0, len(panels) - 1) * gap
    height = header_h + 46.0 + panel_size + footer_h

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width:.0f} {height:.0f}" role="img">',
        '<rect width="100%" height="100%" fill="white"/>',
        '<g font-family="sans-serif">',
        f'<text x="{margin_x}" y="30" font-size="17" font-weight="700" fill="#0F172A">'
        f'So sánh đường đi phủ lưới: {escape(case_name)} ({len(grid_rows)}×{len(grid_rows[0])})</text>',
    ]
    for i, (title, sub, path, color) in enumerate(panels):
        px = margin_x + i * (panel_size + gap)
        parts.extend(_render_panel(grid_rows, start, path, title, sub, px, header_h - 6.0, panel_size, color))

    legend_y = height - 12.0
    parts.extend(
        [
            f'<rect x="{margin_x}" y="{legend_y - 9}" width="10" height="10" fill="#334155"/>',
            f'<text x="{margin_x + 14}" y="{legend_y}" font-size="10.5" fill="#475569">Vật cản</text>',
            f'<rect x="{margin_x + 76}" y="{legend_y - 9}" width="10" height="10" fill="#FEF3C7" stroke="#CBD5E1"/>',
            f'<text x="{margin_x + 90}" y="{legend_y}" font-size="10.5" fill="#475569">Ô đi lặp (overlap)</text>',
            f'<rect x="{margin_x + 206}" y="{legend_y - 9}" width="10" height="10" fill="#FCA5A5" stroke="#CBD5E1"/>',
            f'<text x="{margin_x + 220}" y="{legend_y}" font-size="10.5" fill="#475569">Ô trống bị bỏ sót</text>',
            f'<circle cx="{margin_x + 340}" cy="{legend_y - 4}" r="4.5" fill="#DC2626"/>',
            f'<text x="{margin_x + 350}" y="{legend_y}" font-size="10.5" fill="#475569">Start</text>',
            "</g>",
            "</svg>",
        ]
    )
    return "\n".join(parts)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths_json", type=Path, help="Path to paths.json generated by ccpp.run --save-paths")
    parser.add_argument("--case", help="Case name to render (omit with --all to render every case)")
    parser.add_argument("--all", action="store_true", help="Render one SVG per case into --out directory")
    parser.add_argument("--out", type=Path, required=True, help="Output SVG file (with --case) or directory (with --all)")
    parser.add_argument("--panel-size", type=float, default=240.0)
    args = parser.parse_args()

    records = json.loads(args.paths_json.read_text(encoding="utf-8"))
    by_case: dict[str, list[dict]] = defaultdict(list)
    for rec in records:
        by_case[rec["case"]].append(rec)

    if args.all:
        args.out.mkdir(parents=True, exist_ok=True)
        for case_name, case_records in by_case.items():
            svg = render_case_svg(case_records, panel_size=args.panel_size)
            (args.out / f"{case_name}.svg").write_text(svg, encoding="utf-8")
        print(f"Rendered {len(by_case)} case SVGs to {args.out}")
    else:
        if not args.case:
            parser.error("Specify either --case NAME or --all")
        if args.case not in by_case:
            parser.error(f"Case '{args.case}' not found. Available: {', '.join(by_case)}")
        svg = render_case_svg(by_case[args.case], panel_size=args.panel_size)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(svg, encoding="utf-8")
        print(f"Rendered {args.case} SVG to {args.out}")


if __name__ == "__main__":
    main()
