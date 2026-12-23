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


def astar(grid: Grid, source: Cell, goal: Cell, limit: float = float("inf"), *, trace=None) -> list[Cell] | None:
    """Không kèm source; trả None nếu đầu mút không hợp lệ hoặc không có đường ngắn hơn limit."""
    if not grid.is_free(source) or not grid.is_free(goal):
        return None

    def h(c: Cell) -> int:
        return abs(c[0] - goal[0]) + abs(c[1] - goal[1])

    lower_bound = h(source)
    if lower_bound >= limit:
        return None
    cost, parent = {source: 0}, {}
    heap = [(lower_bound, 0, source)]
    if trace is not None:
        expanded = set()
    while heap:
        _, negative_g, u = heappop(heap)
        if -negative_g != cost[u]:  # Đã tìm được đường ngắn hơn tới u.
            continue
        if trace is not None:
            expanded.add(u)
            trace('search', node=u, goal=goal, g=-negative_g, h=h(u),
                  frontier=frozenset(cost.keys() - expanded), expanded=frozenset(expanded))
        if u == goal:
            route = []
            while u != source:
                route.append(u)
                u = parent[u]
            return route[::-1]
        g = 1 - negative_g
        for v in grid.neighbors(u):
            if v in cost and g >= cost[v]:
                continue
            f = g + h(v)
            if f < limit:  # Manhattan là cận dưới, không cần đưa nhánh hòa/thua vào heap.
                cost[v], parent[v] = g, u
                heappush(heap, (f, -g, v))
    return None


def is_backtracking_point(cell: Cell, uncovered: set[Cell]) -> bool:
    r, c = cell
    return any((r + a, c + b) in uncovered and (r + p, c + q) not in uncovered for (a, b), (p, q) in CORNERS)


def _next_uncovered(cell: Cell, uncovered: set[Cell]) -> Cell | None:
    # uncovered chỉ chứa ô trống tới được, nên không cần kiểm tra biên và tường lần nữa.
    r, c = cell
    for dr, dc in SWEEP:
        neighbor = (r + dr, c + dc)
        if neighbor in uncovered:
            return neighbor
    return None


def plan(grid: Grid, start: Cell, *, trace=None) -> list[Cell]:
    """Optional trace(phase, **details) is for small teaching examples only."""
    uncovered = grid.reachable(start) - {start}
    path = [start]
    border = {start}  # chứa mọi ô đã phủ còn ô kề chưa phủ; ô hết hạn được lọc ở điểm tới hạn
    while uncovered:
        v = _next_uncovered(path[-1], uncovered)
        if v is not None:
            path.append(v)
            uncovered.remove(v)
            border.add(v)
            if trace is not None:
                trace('sweep', cell=v)
            continue
        r, c = path[-1]
        border = {b for b in border if _next_uncovered(b, uncovered) is not None}
        corners = [b for b in border if is_backtracking_point(b, uncovered)]
        candidates = corners or list(border)
        if trace is not None:
            trace('critical')
            trace('candidates' if corners else 'fallback', candidates=tuple(sorted(candidates)))
        # Xét theo khoảng cách Manhattan (cận dưới) và cắt A* theo đường tốt nhất hiện có.
        best = None
        for bound, b in sorted((abs(b[0] - r) + abs(b[1] - c), b) for b in candidates):
            if best is not None and bound >= len(best):
                break
            route = astar(grid, (r, c), b, len(best) if best is not None else float("inf"), trace=trace)
            if route is not None:
                best = route
        if best is None:
            raise RuntimeError("No reachable backtracking point while cells remain")
        path.extend(best)
        if trace is not None:
            for cell in best:
                trace('backtrack', cell=cell, goal=best[-1])
    home = astar(grid, path[-1], start)
    if home is None:
        raise RuntimeError("Cannot return to the start")
    path.extend(home)
    if trace is not None:
        for cell in home:
            trace('home', cell=cell, goal=start)
        trace('done')
    return path
