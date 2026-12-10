from .grid import Cell, Grid


def dfs_walk(grid: Grid, start: Cell) -> list[Cell]:
    """Traverse a DFS tree in both directions to get a closed reference walk."""
    route = [start]
    seen = {start}
    stack = [(start, iter(grid.neighbors(start)))]
    while stack:
        _, neighbors = stack[-1]
        candidate = next(neighbors, None)
        if candidate is None:
            stack.pop()
            if stack:
                route.append(stack[-1][0])
        elif candidate not in seen:
            seen.add(candidate)
            route.append(candidate)
            stack.append((candidate, iter(grid.neighbors(candidate))))
    return route
