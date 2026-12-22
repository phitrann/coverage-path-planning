"""Wavefront coverage (theo Zelinsky và cộng sự 1993) trên lưới 4 hướng, tour khép kín.

Trường khoảng cách tính bằng BFS từ đích; ở đây đích trùng start. Robot luôn sang ô kề chưa phủ
có khoảng cách LỚN nhất, tức là đi xa đích trước rồi phủ dần về. Điều chỉnh so với bài gốc:
- cùng khoảng cách thì ưu tiên đi thẳng;
- ngõ cụt: BFS tới ô chưa phủ gần nhất, đi qua cả ô đã phủ.
Mỗi lần gặp ngõ cụt tốn tối đa O(N), nên thời gian là O(N(1 + D)) với D là số ngõ cụt; bộ nhớ O(N).
"""
from collections import deque

from ccpp.grid import Cell, Grid


def distance_field(grid: Grid, goal: Cell) -> dict[Cell, int]:
    dist = {goal: 0}
    queue = deque([goal])
    while queue:
        u = queue.popleft()
        for v in grid.neighbors(u):
            if v not in dist:
                dist[v] = dist[u] + 1
                queue.append(v)
    return dist


def nearest(grid: Grid, source: Cell, accept) -> list[Cell]:
    """Đường ngắn nhất từ source (không kèm source) tới ô gần nhất thỏa accept."""
    parent = {source: None}
    queue = deque([source])
    while queue:
        u = queue.popleft()
        if accept(u):
            route = []
            while u != source:
                route.append(u)
                u = parent[u]
            return route[::-1]
        for v in grid.neighbors(u):
            if v not in parent:
                parent[v] = u
                queue.append(v)
    raise ValueError("Không có ô thỏa điều kiện")


def plan(grid: Grid, start: Cell) -> list[Cell]:
    if not grid.is_free(start):
        raise ValueError(f"Start is outside free space: {start}")
    dist = distance_field(grid, start)
    uncovered = set(dist) - {start}
    path = [start]
    while uncovered:
        u = path[-1]
        options = [v for v in grid.neighbors(u) if v in uncovered]
        if options:
            before = path[-2] if len(path) > 1 else u
            ahead = (2 * u[0] - before[0], 2 * u[1] - before[1])
            step = [max(options, key=lambda v: (dist[v], v == ahead))]
        else:
            step = nearest(grid, u, uncovered.__contains__)
        path += step
        uncovered.difference_update(step)
    return path + nearest(grid, path[-1], start.__eq__)
