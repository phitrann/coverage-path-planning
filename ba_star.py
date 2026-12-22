"""BA* (theo Viet và cộng sự 2013) trên lưới tĩnh 4 hướng, tour khép kín.

Theo Algorithm 5 của bài: quét boustrophedon theo ưu tiên bắc, nam, đông, tây (Algorithm 3) tới điểm
tới hạn; lập danh sách điểm quay lui theo công thức (6)-(8); chọn điểm gần nhất theo độ dài đường đi
(công thức (9)); dùng A* đi tới đó rồi quét tiếp. Điều chỉnh so với bài gốc:
- bản đồ biết trước, đi 4 hướng, không làm trơn đường A* (A*SPT), và quay về start khi phủ xong;
- bài gốc dừng khi hết điểm quay lui. Trên lưới 4 hướng, lúc đó vẫn có thể còn ô chưa phủ (ví dụ ở
  test_backtracking_fallback), nên ta dùng tiếp mọi ô đã phủ có ô kề chưa phủ để luôn phủ hết.
"""
from heapq import heappop, heappush

from ccpp.grid import Cell, Grid

SWEEP = ((-1, 0), (1, 0), (0, 1), (0, -1))  # bắc, nam, đông, tây
# Sáu cặp (ô cạnh, ô chéo) của công thức (7): điểm quay lui khi ô cạnh chưa phủ còn ô chéo bị chặn hoặc
# đã phủ. Không có hướng bắc: robot luôn đi bắc trước, nên ô đã phủ không còn ô kề phía bắc chưa phủ.
CORNERS = (((0, 1), (1, 1)), ((0, 1), (-1, 1)), ((0, -1), (1, -1)),
           ((0, -1), (-1, -1)), ((1, 0), (1, -1)), ((1, 0), (1, 1)))


def astar(grid: Grid, source: Cell, goal: Cell, limit: float = float("inf")) -> list[Cell] | None:
    """Đường ngắn nhất từ source (không kèm source) tới goal; None nếu không ngắn hơn limit."""
    def h(c: Cell) -> int:
        return abs(c[0] - goal[0]) + abs(c[1] - goal[1])

    cost, parent, closed = {source: 0}, {}, set()
    heap = [(h(source), 0, source)]
    while heap:
        f, negative_g, u = heappop(heap)
        if f >= limit:
            return None
        if u == goal:
            route = []
            while u != source:
                route.append(u)
                u = parent[u]
            return route[::-1]
        if u in closed:
            continue
        closed.add(u)
        g = 1 - negative_g
        for v in grid.neighbors(u):
            if g < cost.get(v, float("inf")):
                cost[v], parent[v] = g, u
                heappush(heap, (g + h(v), -g, v))
    return None


def is_backtracking_point(cell: Cell, uncovered: set[Cell]) -> bool:
    r, c = cell
    return any((r + a, c + b) in uncovered and (r + p, c + q) not in uncovered for (a, b), (p, q) in CORNERS)


def plan(grid: Grid, start: Cell) -> list[Cell]:
    uncovered = grid.reachable(start) - {start}
    path = [start]
    border = {start}  # chứa mọi ô đã phủ còn ô kề chưa phủ; ô hết hạn được lọc ở điểm tới hạn
    while uncovered:
        r, c = path[-1]
        v = next(((r + a, c + b) for a, b in SWEEP if (r + a, c + b) in uncovered), None)
        if v is not None:
            path.append(v)
            uncovered.remove(v)
            border.add(v)
            continue
        border = {b for b in border if any(n in uncovered for n in grid.neighbors(b))}
        candidates = [b for b in border if is_backtracking_point(b, uncovered)] or list(border)
        # Xét theo khoảng cách Manhattan (cận dưới) và cắt A* theo đường tốt nhất hiện có.
        best = None
        for bound, b in sorted((abs(b[0] - r) + abs(b[1] - c), b) for b in candidates):
            if best is not None and bound >= len(best):
                break
            best = astar(grid, (r, c), b, len(best) if best is not None else float("inf")) or best
        path += best
    return path + astar(grid, path[-1], start)
