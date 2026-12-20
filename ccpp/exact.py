"""Exact minimum-cost closed coverage solver using A* (admissible lower bound) and Dijkstra."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from heapq import heappop, heappush
from time import perf_counter_ns

from .evaluate import turn_units
from .grid import Cell, DIRECTIONS, Grid

MAX_EXACT_CELLS = 16
State = tuple[int, int, int]


@dataclass(frozen=True)
class ExactResult:
    path: tuple[Cell, ...]
    cost: int
    expanded: int
    method: str = "astar"
    runtime_ms: float = 0.0


def _build_cycle_turn_lb() -> dict[tuple[int, int], int]:
    """Exact minimum 90-degree turn units on C4 starting at `heading` to cover `dir_mask`."""
    table: dict[tuple[int, int], int] = {}
    for start_h in (-1, 0, 1, 2, 3):
        best = {(start_h, 0): 0}
        queue = [(0, start_h, 0)]
        while queue:
            cost, h, mask = heappop(queue)
            if cost != best[(h, mask)]:
                continue
            for next_h in range(4):
                next_mask = mask | (1 << next_h)
                next_cost = cost + turn_units(h, next_h)
                key = (next_h, next_mask)
                if key not in best or next_cost < best[key]:
                    best[key] = next_cost
                    heappush(queue, (next_cost, next_h, next_mask))
        for target_mask in range(16):
            table[(start_h, target_mask)] = min(
                cost for (_, mask), cost in best.items() if (mask & target_mask) == target_mask
            )
    return table


CYCLE_TURN_LB: dict[tuple[int, int], int] = _build_cycle_turn_lb()


def _all_pairs_shortest_paths(n: int, moves: list[list[tuple[int, int]]]) -> list[list[int]]:
    dist = [[0] * n for _ in range(n)]
    for src in range(n):
        row = [-1] * n
        row[src] = 0
        queue = deque([src])
        while queue:
            u = queue.popleft()
            next_d = row[u] + 1
            for v, _ in moves[u]:
                if row[v] == -1:
                    row[v] = next_d
                    queue.append(v)
        dist[src] = row
    return dist


def _exact_return_costs(
    n: int, start_index: int, moves: list[list[tuple[int, int]]], turn_weight: int
) -> list[dict[int, int]]:
    """Exact min cost (steps + turn_weight * turns) from (u, heading) back to start_index."""
    rev: dict[tuple[int, int], list[tuple[int, int, int]]] = {}
    for u in range(n):
        for v, h_out in moves[u]:
            edges = rev.setdefault((v, h_out), [])
            for h_in in (-1, 0, 1, 2, 3):
                edges.append((u, h_in, 1 + turn_weight * turn_units(h_in, h_out)))

    best: dict[tuple[int, int], int] = {}
    queue: list[tuple[int, int, int]] = []
    for h in (-1, 0, 1, 2, 3):
        best[(start_index, h)] = 0
        heappush(queue, (0, start_index, h))

    while queue:
        cost, v, h_out = heappop(queue)
        if cost != best[(v, h_out)]:
            continue
        for u, h_in, weight in rev.get((v, h_out), ()):
            new_cost = cost + weight
            key = (u, h_in)
            if key not in best or new_cost < best[key]:
                best[key] = new_cost
                heappush(queue, (new_cost, u, h_in))

    return [{h: best[(u, h)] for h in (-1, 0, 1, 2, 3)} for u in range(n)]


def _prim_mst_length(nodes: list[int], dist: list[list[int]]) -> int:
    k = len(nodes)
    if k <= 1:
        return 0
    in_tree = [False] * k
    in_tree[0] = True
    min_edge = [dist[nodes[0]][nodes[i]] for i in range(k)]
    total = 0
    for _ in range(k - 1):
        best_idx = -1
        best_val = 10**9
        for i in range(1, k):
            if not in_tree[i] and min_edge[i] < best_val:
                best_val = min_edge[i]
                best_idx = i
        in_tree[best_idx] = True
        total += best_val
        u = nodes[best_idx]
        du = dist[u]
        for i in range(1, k):
            if not in_tree[i]:
                d = du[nodes[i]]
                if d < min_edge[i]:
                    min_edge[i] = d
    return total


def solve_exact(
    grid: Grid,
    start: Cell,
    turn_weight: int = 1,
    method: str = "astar",
    max_cells: int = MAX_EXACT_CELLS,
) -> ExactResult:
    """Exact minimum-cost closed covering walk on (cell, incoming_heading, covered_mask).

    method:
      - "astar" (default): A* with admissible lower bound combining:
          (1) Step LB = max(a_min + MST(U) + r_min, max_{w in U}(dist[u,w] + dist[w,s]))
          (2) Turn LB = exact minimum 4-cycle direction-coverage turn cost from heading
          (3) Exact return-to-start cost when U is empty.
      - "dijkstra": uninformed Dijkstra baseline (h = 0) for node-expansion ablation.
    """
    if turn_weight < 0:
        raise ValueError("Turn weight must be non-negative")
    if method not in ("astar", "dijkstra"):
        raise ValueError("Exact solver method must be 'astar' or 'dijkstra'")

    started = perf_counter_ns()
    cells = sorted(grid.reachable(start))
    n = len(cells)
    if n > max_cells:
        raise ValueError(f"Exact solver supports at most {max_cells} reachable cells")
    indices = {cell: index for index, cell in enumerate(cells)}
    start_index = indices[start]
    moves = [
        [
            (indices[neighbor], DIRECTIONS.index((neighbor[0] - row, neighbor[1] - col)))
            for neighbor in grid.neighbors((row, col))
        ]
        for row, col in cells
    ]
    goal_mask = (1 << n) - 1
    initial: State = (start_index, -1, 1 << start_index)
    best: dict[State, int] = {initial: 0}
    parent: dict[State, State] = {}
    expanded = 0

    if method == "dijkstra":
        queue: list[tuple[int, State]] = [(0, initial)]
        while queue:
            cost, state = heappop(queue)
            if cost != best[state]:
                continue
            position, heading, mask = state
            expanded += 1
            if position == start_index and mask == goal_mask:
                path = [start]
                while state != initial:
                    state = parent[state]
                    path.append(cells[state[0]])
                runtime_ms = (perf_counter_ns() - started) / 1_000_000
                return ExactResult(tuple(reversed(path)), cost, expanded, method, runtime_ms)
            for next_position, next_heading in moves[position]:
                next_mask = mask | (1 << next_position)
                next_state = (next_position, next_heading, next_mask)
                next_cost = cost + 1 + turn_weight * turn_units(heading, next_heading)
                if next_state not in best or next_cost < best[next_state]:
                    best[next_state] = next_cost
                    parent[next_state] = state
                    heappush(queue, (next_cost, next_state))
        raise RuntimeError("No closed covering walk found on the reachable component")

    # A* with admissible lower bound
    dist = _all_pairs_shortest_paths(n, moves)
    ret_cost = _exact_return_costs(n, start_index, moves, turn_weight)
    rows_coord = [r for r, _ in cells]
    cols_coord = [c for _, c in cells]
    r_start, c_start = cells[start_index]

    # Cache per unvisited bitmask: (nodes, mst_len, r_min, u_rmin, u_rmax, u_cmin, u_cmax)
    mask_cache: dict[int, tuple[list[int], int, int, int, int, int, int]] = {}

    def unvisited_info(unvisited_mask: int) -> tuple[list[int], int, int, int, int, int, int]:
        cached = mask_cache.get(unvisited_mask)
        if cached is not None:
            return cached
        nodes: list[int] = []
        m = unvisited_mask
        while m:
            lsb = m & -m
            nodes.append(lsb.bit_length() - 1)
            m ^= lsb
        mst_len = _prim_mst_length(nodes, dist)
        r_min = min(dist[w][start_index] for w in nodes)
        u_rmin = min(rows_coord[w] for w in nodes)
        u_rmax = max(rows_coord[w] for w in nodes)
        u_cmin = min(cols_coord[w] for w in nodes)
        u_cmax = max(cols_coord[w] for w in nodes)
        info = (nodes, mst_len, r_min, u_rmin, u_rmax, u_cmin, u_cmax)
        mask_cache[unvisited_mask] = info
        return info

    def heuristic(position: int, heading: int, mask: int) -> int:
        unvisited_mask = goal_mask ^ mask
        if unvisited_mask == 0:
            return ret_cost[position][heading]
        nodes, mst_len, r_min, u_rmin, u_rmax, u_cmin, u_cmax = unvisited_info(unvisited_mask)
        du = dist[position]
        a_min = 10**9
        max_detour = 0
        for w in nodes:
            dw = du[w]
            if dw < a_min:
                a_min = dw
            detour = dw + dist[w][start_index]
            if detour > max_detour:
                max_detour = detour
        step_lb = a_min + mst_len + r_min
        if max_detour > step_lb:
            step_lb = max_detour
        if turn_weight == 0:
            return step_lb

        r_u = rows_coord[position]
        c_u = cols_coord[position]
        r_min_all = u_rmin if u_rmin < r_u else r_u
        if r_start < r_min_all:
            r_min_all = r_start
        r_max_all = u_rmax if u_rmax > r_u else r_u
        if r_start > r_max_all:
            r_max_all = r_start
        c_min_all = u_cmin if u_cmin < c_u else c_u
        if c_start < c_min_all:
            c_min_all = c_start
        c_max_all = u_cmax if u_cmax > c_u else c_u
        if c_start > c_max_all:
            c_max_all = c_start

        dir_mask = 0
        if r_min_all < r_u or r_start < r_max_all:
            dir_mask |= 1  # North (-1, 0)
        if c_max_all > c_u or c_start > c_min_all:
            dir_mask |= 2  # East (0, +1)
        if r_max_all > r_u or r_start > r_min_all:
            dir_mask |= 4  # South (+1, 0)
        if c_min_all < c_u or c_start < c_max_all:
            dir_mask |= 8  # West (0, -1)
        return step_lb + turn_weight * CYCLE_TURN_LB[(heading, dir_mask)]

    h0 = heuristic(start_index, -1, 1 << start_index)
    # Tie-break on same f: prefer smaller remaining cells (larger bit_count), then larger g
    astar_queue: list[tuple[int, int, int, State]] = [(h0, n - 1, 0, initial)]

    while astar_queue:
        _, _, g_cost, state = heappop(astar_queue)
        if g_cost != best[state]:
            continue
        position, heading, mask = state
        expanded += 1
        if position == start_index and mask == goal_mask:
            path = [start]
            while state != initial:
                state = parent[state]
                path.append(cells[state[0]])
            runtime_ms = (perf_counter_ns() - started) / 1_000_000
            return ExactResult(tuple(reversed(path)), g_cost, expanded, method, runtime_ms)
        for next_position, next_heading in moves[position]:
            next_mask = mask | (1 << next_position)
            next_state = (next_position, next_heading, next_mask)
            next_g = g_cost + 1 + turn_weight * turn_units(heading, next_heading)
            if next_state not in best or next_g < best[next_state]:
                best[next_state] = next_g
                parent[next_state] = state
                h_val = heuristic(next_position, next_heading, next_mask)
                rem_cells = n - next_mask.bit_count()
                heappush(astar_queue, (next_g + h_val, rem_cells, next_g, next_state))

    raise RuntimeError("No closed covering walk found on the reachable component")
