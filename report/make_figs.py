"""Hình minh họa ba thuật toán cho Mục 3: python3 -m report.make_figs (cần rsvg-convert).

Đường đi lấy trực tiếp từ stc_turns, wavefront và ba_star, nên hình đổi theo khi sửa thuật toán.
"""
import subprocess
from pathlib import Path

import ba_star
import stc_turns
import wavefront
from ccpp.grid import Grid

OUT = Path(__file__).resolve().parent / "figs"
S = 40  # px mỗi ô
COVER, LINK, TREE = "#0F766E", "#EA580C", "#1D4ED8"

STC_ROWS = ("........", "........", "..##....", "..#.....", "........", "........", "......#.", "........")
WAVE_ROWS = (".......", "..#....", "..#.##.", "..#....", ".......")
BA_ROWS = ("........", "..##....", "..##....", "........", ".....##.", "........")


def cells(rows, missed=()):
    out = []
    for r, row in enumerate(rows):
        for c, tile in enumerate(row):
            fill = "#334155" if tile == "#" else "#FCA5A5" if (r, c) in missed else "white"
            out.append(f'<rect x="{c * S}" y="{r * S}" width="{S}" height="{S}" fill="{fill}" stroke="#CBD5E1"/>')
    return out


def line(a, b, color, width=4.0, extra=""):
    (y1, x1), (y2, x2) = ((p[0] * S + S / 2, p[1] * S + S / 2) for p in (a, b))
    return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{width}" '
            f'stroke-linecap="round" {extra}/>')


def dot(p, color, radius=7.0):
    return f'<circle cx="{p[1] * S + S / 2}" cy="{p[0] * S + S / 2}" r="{radius}" fill="{color}" stroke="white"/>'


def trace(path):
    """Bước vào ô mới vẽ liền; bước vào ô đã phủ vẽ nét đứt và lệch nhẹ để không bị che."""
    seen, out = {path[0]}, []
    for a, b in zip(path, path[1:]):
        if b in seen:
            shift = [(p[0] + 0.14, p[1] + 0.14) for p in (a, b)]
            out.append(line(*shift, LINK, 3, 'stroke-dasharray="5 6"'))
        else:
            out.append(line(a, b, COVER))
        seen.add(b)
    return out + [dot(path[0], "#DC2626")]


def save(name, rows, body):
    w, h = len(rows[0]) * S, len(rows) * S
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-2 -2 {w + 4} {h + 4}" width="{w + 4}" height="{h + 4}" '
           f'font-family="sans-serif">{"".join(body)}</svg>')
    subprocess.run(["rsvg-convert", "-f", "pdf", "-o", OUT / f"{name}.pdf"], input=svg.encode(), check=True)


def main():
    start = (0, 0)
    grid = Grid(STC_ROWS)
    graph = stc_turns.coarse_graph(grid, start)
    parent = stc_turns.dfs_tree(graph)
    path = stc_turns.tour(graph, parent, start)
    body = cells(STC_ROWS, grid.reachable(start) - set(path))
    body += [f'<path d="M{i * 2 * S} 0V{8 * S}M0 {i * 2 * S}H{8 * S}" stroke="#64748B" stroke-width="1.6"/>' for i in range(5)]
    body += [line((2 * a[0] + .5, 2 * a[1] + .5), (2 * b[0] + .5, 2 * b[1] + .5), TREE, 5) for a, b in parent.items() if b]
    body += [dot((2 * a[0] + .5, 2 * a[1] + .5), TREE, 6) for a in graph]
    body += [line(a, b, COVER, 3) for a, b in zip(path, path[1:])] + [dot(start, "#DC2626")]
    save("algo_stc", STC_ROWS, body)

    grid = Grid(WAVE_ROWS)
    body = cells(WAVE_ROWS)
    body += trace(wavefront.plan(grid, start))
    body += [f'<text x="{c * S + 4}" y="{r * S + 13}" font-size="12" fill="#1E293B">{d}</text>'
             for (r, c), d in wavefront.distance_field(grid, start).items()]
    save("algo_wavefront", WAVE_ROWS, body)

    start = (5, 0)
    save("algo_bastar", BA_ROWS, cells(BA_ROWS) + trace(ba_star.plan(Grid(BA_ROWS), start)))


if __name__ == "__main__":
    main()
