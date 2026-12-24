"""Render side-by-side SVG path comparisons from paths.json exported by ccpp.run --save-paths."""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from html import escape
from pathlib import Path

from .evaluate import measure_path
from .grid import Grid

PANEL_COLORS = ("#0F766E", "#B45309", "#1D4ED8", "#7C3AED", "#BE123C")
# Mỗi thuật toán giữ một màu trong mọi hình; biến thể (STC-DFS, STC đổi cạnh...) dùng màu của thuật toán gốc.
PLANNER_COLORS = {"STC": "#0F766E", "Wavefront": "#B45309", "BA*": "#1D4ED8"}


def planner_color(planner: str, index: int = 0) -> str:
    spare = PANEL_COLORS[3:]
    return next((c for name, c in PLANNER_COLORS.items() if planner.startswith(name)), spare[index % len(spare)])


def vn(value: float) -> str:
    """Số kiểu Việt Nam: 10.000 và 0,5."""
    return f"{value:,.10g}".translate(str.maketrans(",.", ".,"))


def _render_panel(
    grid_rows: list[str],
    start: tuple[int, int],
    path: list[list[int]],
    title: str,
    stats: tuple[int, int, int] | None,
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

    middle = f'x="{origin_x + panel_size / 2:.1f}" text-anchor="middle"'
    parts = [f'<text {middle} y="{origin_y + 14:.1f}" font-size="15" font-weight="700" fill="#1E293B">{escape(title)}</text>']
    if stats is not None:
        steps, turns, cost = stats
        parts.append(
            f'<text {middle} y="{origin_y + 33:.1f}" font-size="14" fill="#475569">L = {vn(steps)}, '
            f'T<tspan dy="3" font-size="10">90</tspan><tspan dx="4" dy="-3">= {vn(turns)}, J = {vn(cost)}</tspan></text>'
        )
    parts += [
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
                    f'fill="#FDE68A"{cell_stroke}/>'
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

    panels = []
    for idx, rec in enumerate(records):
        coverage, steps, turns, cost = (rec.get(k) for k in ("coverage_pct", "steps", "turns_90", "cost"))
        title = f"{rec['planner']}: " + (rec.get("status", "") if coverage is None else f"phủ {vn(round(coverage, 1))}%")
        stats = None if coverage is None else (steps, turns, cost)
        panels.append((title, stats, rec["path"], planner_color(rec["planner"], idx)))

    if first.get("optimal_path"):
        opt_path, opt_cost = first["optimal_path"], first.get("optimal_cost")
        best = measure_path(Grid(tuple(grid_rows)), start, [tuple(cell) for cell in opt_path])
        panels.append(("Exact A* (tối ưu)", (best.steps, best.turns_90, opt_cost), opt_path, "#16A34A"))

    gap, margin_x = 24.0, 8.0
    width = margin_x * 2 + len(panels) * panel_size + (len(panels) - 1) * gap
    height = 46.0 + panel_size + 34.0

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width:.0f} {height:.0f}" role="img">',
        '<rect width="100%" height="100%" fill="white"/>',
        '<g font-family="sans-serif">',
    ]
    for i, (title, stats, path, color) in enumerate(panels):
        px = margin_x + i * (panel_size + gap)
        parts.extend(_render_panel(grid_rows, start, path, title, stats, px, 2.0, panel_size, color))

    # Chú giải chỉ gồm những loại ô có trong hình.
    reachable = Grid(tuple(grid_rows)).reachable(start)
    walks = [Counter(tuple(cell) for cell in path[:-1]) for _, _, path, _ in panels]
    legend = [
        ("Vật cản", "#334155", any("#" in row for row in grid_rows)),
        ("Ô đi lặp", "#FDE68A", any(count > 1 for walk in walks for count in walk.values())),
        ("Ô bị bỏ sót", "#FCA5A5", any(reachable - walk.keys() - {start} for walk in walks)),
    ]
    x, y = margin_x, height - 9.0
    for label, color, present in legend:
        if present:
            parts.append(f'<rect x="{x}" y="{y - 11}" width="12" height="12" fill="{color}" stroke="#94A3B8" stroke-width="0.6"/>')
            parts.append(f'<text x="{x + 17}" y="{y}" font-size="14" fill="#475569">{label}</text>')
            x += 36 + 7.5 * len(label)
    parts.append(f'<circle cx="{x + 5}" cy="{y - 5}" r="5" fill="#DC2626"/>')
    parts.append(f'<text x="{x + 15}" y="{y}" font-size="14" fill="#475569">Xuất phát</text>')
    return "\n".join([*parts, "</g>", "</svg>"])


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
