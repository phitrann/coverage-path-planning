# """STC (Gabriely & Rimon 2001): đi vòng quanh cây khung DFS trên các siêu ô 2x2 trống hoàn toàn.

# Phần dựng siêu ô, cây DFS và tour dùng chung với stc_turns.py.
# """
# from stc_turns import plan_dfs as plan  # noqa: F401

from __future__ import annotations

from collections import deque
from typing import Protocol 


Coord = tuple[int, int]


class GridProtocol(Protocol):
    rows: tuple[str, ...]

    def neighbors(self, cell: Coord) -> list[Coord] | tuple[Coord, ...]: ...


_DIRS: tuple[Coord, ...] = ((-1, 0), (0, 1), (1, 0), (0, -1))  # N, E, S, W


def _is_free(rows: tuple[str, ...], r: int, c: int) -> bool:
    return 0 <= r < len(rows) and 0 <= c < len(rows[0]) and rows[r][c] == "."


def _build_super_grid(rows: tuple[str, ...]) -> tuple[int, int, set[Coord]]:
    """Chia lưới mịn thành siêu ô 2x2 bảo thủ (cả 4 ô con đều là '.')."""
    height = len(rows)
    width = len(rows[0]) if height else 0
    sr_count = height // 2
    sc_count = width // 2
    free_super: set[Coord] = set()

    for sr in range(sr_count):
        for sc in range(sc_count):
            r0, c0 = 2 * sr, 2 * sc
            if (
                _is_free(rows, r0, c0)
                and _is_free(rows, r0, c0 + 1)
                and _is_free(rows, r0 + 1, c0)
                and _is_free(rows, r0 + 1, c0 + 1)
            ):
                free_super.add((sr, sc))

    return sr_count, sc_count, free_super


def _dfs_spanning_tree(
    start_super: Coord,
    free_super: set[Coord],
    sr_count: int,
    sc_count: int,
) -> dict[Coord, set[Coord]]:
    """Xây cây khung DFS trên đồ thị siêu ô 4-connected (N, E, S, W)."""
    adj: dict[Coord, set[Coord]] = {cell: set() for cell in free_super}
    if start_super not in free_super:
        return adj

    visited: set[Coord] = {start_super}
    stack: list[Coord] = [start_super]

    while stack:
        sr, sc = stack[-1]
        moved = False
        for dr, dc in _DIRS:
            nsr, nsc = sr + dr, sc + dc
            nxt = (nsr, nsc)
            if 0 <= nsr < sr_count and 0 <= nsc < sc_count and nxt in free_super and nxt not in visited:
                visited.add(nxt)
                adj[(sr, sc)].add(nxt)
                adj[nxt].add((sr, sc))
                stack.append(nxt)
                moved = True
                break
        if not moved:
            stack.pop()

    return adj


def _subcells_of_super(sr: int, sc: int) -> tuple[Coord, Coord, Coord, Coord]:
    """Trả về 4 ô con theo chiều kim đồng hồ: NW, NE, SE, SW."""
    r0, c0 = 2 * sr, 2 * sc
    return (r0, c0), (r0, c0 + 1), (r0 + 1, c0 + 1), (r0 + 1, c0)


def _build_circumnavigation_graph(
    free_super: set[Coord],
    tree_adj: dict[Coord, set[Coord]],
) -> dict[Coord, list[Coord]]:
    """
    Dựng đồ thị bám biên (circumnavigation) trên lưới mịn:
    - Mỗi siêu ô có chu trình 4 ô con (NW-NE-SE-SW).
    - Mỗi cạnh cây khung nối 2 siêu ô kề nhau sẽ bắc cầu qua 2 cặp ô con đối diện
      và gỡ 2 cạnh biên chắn ngang giữa hai siêu ô đó.
    """
    sub_adj: dict[Coord, set[Coord]] = {}

    for sr, sc in free_super:
        nw, ne, se, sw = _subcells_of_super(sr, sc)
        for u in (nw, ne, se, sw):
            sub_adj.setdefault(u, set())
        cycle = (nw, ne, se, sw)
        for i in range(4):
            a, b = cycle[i], cycle[(i + 1) % 4]
            sub_adj[a].add(b)
            sub_adj[b].add(a)

    for (sr, sc), neighbors in tree_adj.items():
        r0, c0 = 2 * sr, 2 * sc
        for nsr, nsc in neighbors:
            if (nsr, nsc) < (sr, sc):
                continue
            nr0, nc0 = 2 * nsr, 2 * nsc
            if nsr == sr + 1 and nsc == sc:
                # Cạnh Nam: gỡ (SW, SE) và (nNW, nNE), nối (SW, nNW) và (SE, nNE)
                sw, se = (r0 + 1, c0), (r0 + 1, c0 + 1)
                nnw, nne = (nr0, nc0), (nr0, nc0 + 1)
                sub_adj[sw].discard(se)
                sub_adj[se].discard(sw)
                sub_adj[nnw].discard(nne)
                sub_adj[nne].discard(nnw)
                sub_adj[sw].add(nnw)
                sub_adj[nnw].add(sw)
                sub_adj[se].add(nne)
                sub_adj[nne].add(se)
            elif nsr == sr and nsc == sc + 1:
                # Cạnh Đông: gỡ (NE, SE) và (nNW, nSW), nối (NE, nNW) và (SE, nSW)
                ne, se = (r0, c0 + 1), (r0 + 1, c0 + 1)
                nnw, nsw = (nr0, nc0), (nr0 + 1, nc0)
                sub_adj[ne].discard(se)
                sub_adj[se].discard(ne)
                sub_adj[nnw].discard(nsw)
                sub_adj[nsw].discard(nnw)
                sub_adj[ne].add(nnw)
                sub_adj[nnw].add(ne)
                sub_adj[se].add(nsw)
                sub_adj[nsw].add(se)

    return {u: sorted(vs) for u, vs in sub_adj.items()}


def _shortest_fine_path(
    rows: tuple[str, ...],
    src: Coord,
    dst: Coord,
) -> list[Coord]:
    if src == dst:
        return [src]
    q: deque[Coord] = deque([src])
    parent: dict[Coord, Coord | None] = {src: None}
    while q:
        r, c = q.popleft()
        if (r, c) == dst:
            break
        for dr, dc in _DIRS:
            nxt = (r + dr, c + dc)
            if nxt not in parent and _is_free(rows, nxt[0], nxt[1]):
                parent[nxt] = (r, c)
                q.append(nxt)
    if dst not in parent:
        return [src]
    out: list[Coord] = []
    cur: Coord | None = dst
    while cur is not None:
        out.append(cur)
        cur = parent[cur]
    out.reverse()
    return out


def plan(grid: GridProtocol, start: Coord) -> list[Coord]:
    """Lập lịch phủ kín lưới bằng STC (DFS spanning tree + bám biên khép kín)."""
    rows = grid.rows
    if not rows or not _is_free(rows, start[0], start[1]):
        return [start]

    sr_count, sc_count, free_super = _build_super_grid(rows)
    start_super = (start[0] // 2, start[1] // 2)

    if start_super not in free_super:
        return [start]

    tree_adj = _dfs_spanning_tree(start_super, free_super, sr_count, sc_count)
    sub_adj = _build_circumnavigation_graph(free_super, tree_adj)

    # Tìm chu trình Euler/Hamilton bám biên bắt đầu và kết thúc tại start
    target_subcells: set[Coord] = set(sub_adj.keys())
    visited_sub: set[Coord] = {start}
    tour: list[Coord] = [start]

    # Duyệt theo quy tắc bám biên (ưu tiên rẽ phải tương đối so với hướng trước)
    prev_dir_idx = 1  # Đông mặc định
    cur = start

    def _step_toward_unvisited(origin: Coord, prev_idx: int) -> tuple[Coord, int] | None:
        r, c = origin
        order = [(prev_idx + 1) % 4, prev_idx, (prev_idx + 3) % 4, (prev_idx + 2) % 4]
        for idx in order:
            dr, dc = _DIRS[idx]
            nxt = (r + dr, c + dc)
            if nxt in sub_adj[origin] and nxt not in visited_sub:
                return nxt, idx
        return None

    while len(visited_sub) < len(target_subcells):
        nxt_step = _step_toward_unvisited(cur, prev_dir_idx)
        if nxt_step is not None:
            nxt, prev_dir_idx = nxt_step
            visited_sub.add(nxt)
            tour.append(nxt)
            cur = nxt
            continue

        # Nếu kẹt trên đồ thị bám biên, nối ngắn nhất qua sub_adj tới ô chưa thăm gần nhất
        q: deque[Coord] = deque([cur])
        parent: dict[Coord, Coord | None] = {cur: None}
        goal: Coord | None = None
        while q:
            u = q.popleft()
            if u not in visited_sub:
                goal = u
                break
            for v in sub_adj[u]:
                if v not in parent:
                    parent[v] = u
                    q.append(v)

        if goal is None:
            break

        seg: list[Coord] = []
        node: Coord | None = goal
        while node is not None and node != cur:
            seg.append(node)
            node = parent[node]
        seg.reverse()

        for nxt in seg:
            prev_dir_idx = _DIRS.index((nxt[0] - cur[0], nxt[1] - cur[1]))
            visited_sub.add(nxt)
            tour.append(nxt)
            cur = nxt

    # Khép kín về start bằng đường đi ngắn nhất trên đồ thị bám biên (hoặc lưới mịn)
    if tour[-1] != start:
        q = deque([tour[-1]])
        parent = {tour[-1]: None}
        while q:
            u = q.popleft()
            if u == start:
                break
            for v in sub_adj.get(u, ()):
                if v not in parent:
                    parent[v] = u
                    q.append(v)
        if start in parent:
            back: list[Coord] = []
            node = start
            while node is not None and node != tour[-1]:
                back.append(node)
                node = parent[node]
            back.reverse()
            tour.extend(back)
        else:
            tour.extend(_shortest_fine_path(rows, tour[-1], start)[1:])

    return tour

stc_plan = plan