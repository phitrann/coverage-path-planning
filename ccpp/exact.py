from dataclasses import dataclass
from heapq import heappop, heappush

from .evaluate import turn_units
from .grid import Cell, DIRECTIONS, Grid

MAX_EXACT_CELLS = 12
State = tuple[int, int, int]


@dataclass(frozen=True)
class ExactResult:
    path: tuple[Cell, ...]
    cost: int
    expanded: int


def solve_exact(grid: Grid, start: Cell, turn_weight: int = 1) -> ExactResult:
    """Dijkstra over (cell index, incoming heading, covered-cell mask)."""
    if turn_weight < 0:
        raise ValueError("Turn weight must be non-negative")
    cells = sorted(grid.reachable(start))
    if len(cells) > MAX_EXACT_CELLS:
        raise ValueError(f"Exact solver supports at most {MAX_EXACT_CELLS} reachable cells")
    indices = {cell: index for index, cell in enumerate(cells)}
    start_index = indices[start]
    moves = [
        [
            (indices[neighbor], DIRECTIONS.index((neighbor[0] - row, neighbor[1] - col)))
            for neighbor in grid.neighbors((row, col))
        ]
        for row, col in cells
    ]
    goal_mask = (1 << len(cells)) - 1
    initial = (start_index, -1, 1 << start_index)
    best = {initial: 0}
    parent: dict[State, State] = {}
    queue = [(0, initial)]
    expanded = 0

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
            return ExactResult(tuple(reversed(path)), cost, expanded)
        for next_position, next_heading in moves[position]:
            next_mask = mask | (1 << next_position)
            next_state = (next_position, next_heading, next_mask)
            next_cost = cost + 1 + turn_weight * turn_units(heading, next_heading)
            if next_state not in best or next_cost < best[next_state]:
                best[next_state] = next_cost
                parent[next_state] = state
                heappush(queue, (next_cost, next_state))

    raise RuntimeError("No closed covering walk found on the reachable component")
