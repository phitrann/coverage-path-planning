"""STC giảm số lần quay bằng cách tối ưu cây khung (T10, Mục 5.3).

Siêu ô = khối 2x2 trống hoàn toàn. Cây khung trên các siêu ô cho một tour khép kín đi vòng
quanh cây, thăm mỗi ô của vùng siêu ô đúng một lần. Vì vậy độ dài tour luôn là 4B (B = số
siêu ô) với MỌI cây khung; cây chỉ quyết định số lần quay.

Tính chất dùng để tối ưu: ô ở góc giữa hai phía kề nhau của siêu ô phải quay 90 độ khi và chỉ
khi hai phía đó cùng có cạnh cây hoặc cùng không có. Số lần quay của cả tour là tổng theo từng
siêu ô, nên đổi một cạnh cây chỉ ảnh hưởng các siêu ô ở đầu cạnh.
"""
import random

from ccpp.grid import DIRECTIONS, Cell, Grid  # thứ tự: bắc, đông, nam, tây

# TURNS[mask]: số lần quay trong siêu ô có tập phía nối cây là mask (bit i = DIRECTIONS[i]).
TURNS = [sum((m >> i & 1) == (m >> (i + 1) % 4 & 1) for i in range(4)) for m in range(16)]


def coarse_graph(grid: Grid, start: Cell) -> dict[Cell, dict[Cell, int]]:
    """Siêu ô nối được với siêu ô chứa start -> {siêu ô kề: chỉ số hướng}. Rỗng nếu khối của start bị chiếm."""

    def free(b: Cell) -> bool:
        return all(grid.is_free((2 * b[0] + i, 2 * b[1] + j)) for i in (0, 1) for j in (0, 1))

    root = (start[0] // 2, start[1] // 2)
    if not free(root):
        return {}
    graph: dict[Cell, dict[Cell, int]] = {root: {}}
    queue = [root]
    for b in queue:
        for d, (dr, dc) in enumerate(DIRECTIONS):
            n = (b[0] + dr, b[1] + dc)
            if n in graph or free(n):
                if n not in graph:
                    graph[n] = {}
                    queue.append(n)
                graph[b][n] = d
    return graph


def dfs_tree(graph) -> dict[Cell, Cell | None]:
    """Cây DFS theo thứ tự hướng cố định, dạng {siêu ô: cha}."""
    root = next(iter(graph))
    parent = {root: None}
    stack = [(root, iter(graph[root]))]
    while stack:
        b, it = stack[-1]
        n = next((x for x in it if x not in parent), None)
        if n is None:
            stack.pop()
        else:
            parent[n] = b
            stack.append((n, iter(graph[n])))
    return parent


def line_tree(graph) -> dict[Cell, Cell | None]:
    """Kruskal ưu tiên cạnh một phương (ngang hoặc dọc) để có nhánh thẳng dài; lấy phương ít quay hơn."""
    best = None
    for axis in (1, 0):  # 1: ngang trước, 0: dọc trước
        edges = sorted(((a, b) for a in graph for b, d in graph[a].items() if d in (1, 2)),
                       key=lambda e: graph[e[0]][e[1]] % 2 != axis)
        root_of = {b: b for b in graph}

        def find(b):
            while root_of[b] != b:
                root_of[b] = root_of[root_of[b]]
                b = root_of[b]
            return b

        adjacent = {b: [] for b in graph}
        for a, b in edges:
            ra, rb = find(a), find(b)
            if ra != rb:
                root_of[ra] = rb
                adjacent[a].append(b)
                adjacent[b].append(a)
        root = next(iter(graph))
        parent = {root: None}
        queue = [root]
        for b in queue:
            for n in adjacent[b]:
                if n not in parent:
                    parent[n] = b
                    queue.append(n)
        turns = tour_turns(masks(graph, parent))
        if best is None or turns < best[0]:
            best = turns, parent
    return best[1]


def masks(graph, parent) -> dict[Cell, int]:
    mask = dict.fromkeys(graph, 0)
    for b, p in parent.items():
        if p is not None:
            mask[b] |= 1 << graph[b][p]
            mask[p] |= 1 << graph[p][b]
    return mask


def tour_turns(mask) -> int:
    """Số lần quay của tour khép kín, tính cả chỗ quay tại start (measure_path không tính chỗ này)."""
    return sum(TURNS[m] for m in mask.values())


def change_in_turns(graph, mask, a, b) -> int:
    """Số lần quay thay đổi nếu thêm (hoặc bỏ) cạnh cây (a, b). Chỉ hai siêu ô a và b bị ảnh hưởng."""
    return (TURNS[mask[a] ^ 1 << graph[a][b]] - TURNS[mask[a]]
            + TURNS[mask[b] ^ 1 << graph[b][a]] - TURNS[mask[b]])


def flip(graph, mask, a, b) -> None:
    """Thêm cạnh cây (a, b) vào mask nếu chưa có, bỏ đi nếu đang có."""
    mask[a] ^= 1 << graph[a][b]
    mask[b] ^= 1 << graph[b][a]


def climb(parent, u: Cell, v: Cell) -> tuple[list[Cell], list[Cell]]:
    """Đường trong cây từ u tới v, chia hai nhánh gặp nhau ở tổ tiên chung gần nhất.

    Mỗi ô c trong hai nhánh đại diện cho cạnh (c, parent[c]). Leo luân phiên từ hai phía nên thời gian
    luôn tỉ lệ với độ dài đường đi, không phụ thuộc độ sâu của cây.
    """
    branches, index, side = ([u], [v]), {u: 0, v: 0}, 0
    while True:
        p = parent[branches[side][-1]]
        if p in index:  # gặp nhánh bên kia: bỏ phần của nhánh đó từ p trở lên
            del branches[1 - side][index[p]:]
            return branches
        if p is not None:
            index[p] = len(branches[side])
            branches[side].append(p)
        side = 1 - side


def exchange(graph, parent, trials: int, rng=random) -> dict[Cell, Cell | None]:
    """Đổi cạnh cây: thêm một cạnh ngoài cây, bỏ cạnh tốt nhất trên chu trình; nhận nếu không tăng số lần quay."""
    parent = dict(parent)
    mask = masks(graph, parent)
    edges = [(a, b) for a in graph for b, d in graph[a].items() if d in (1, 2)]
    if len(edges) < len(graph):  # đồ thị là cây: không có gì để đổi
        return parent
    for _ in range(trials):
        u, v = rng.choice(edges)
        if parent[u] == v or parent[v] == u:  # đã là cạnh cây
            continue
        # Thêm (u, v). Chu trình vừa tạo gồm (u, v) và đường trong cây từ u tới v.
        branches = climb(parent, u, v)
        added = change_in_turns(graph, mask, u, v)
        flip(graph, mask, u, v)
        # Tìm cạnh nên bỏ nhất; bằng nhau thì lấy cạnh gặp trước, phía u trước phía v.
        removed, side, i = min((change_in_turns(graph, mask, c, parent[c]), side, i)
                               for side in (0, 1) for i, c in enumerate(branches[side]))
        if added + removed > 0:  # tệ hơn cây cũ: hoàn lại
            flip(graph, mask, u, v)
            continue
        cut = branches[side][i]
        flip(graph, mask, cut, parent[cut])
        # Bỏ (cut, cha của cut) làm nhánh từ u (hoặc v) tới cut rời khỏi gốc. Treo nhánh này vào đầu
        # kia của cạnh mới bằng cách đảo chiều cha-con của từng ô trên nhánh.
        new_parent = (v, u)[side]
        for c in branches[side][:i + 1]:
            parent[c] = new_parent
            new_parent = c
    return parent


def tour(graph, parent, start: Cell) -> list[Cell]:
    """Đi vòng quanh cây theo chiều kim đồng hồ, bắt đầu và kết thúc tại start."""
    if not graph:
        return [start]
    mask = masks(graph, parent)
    path = [start]
    r, c = start
    while True:
        # Phía ngoài của ô: góc tây-bắc -> bắc, đông-bắc -> đông, đông-nam -> nam, tây-nam -> tây.
        side = (0, 1, 3, 2)[2 * (r % 2) + c % 2]
        crossing = mask[r // 2, c // 2] >> side & 1
        dr, dc = DIRECTIONS[side if crossing else (side + 1) % 4]
        r, c = r + dr, c + dc
        path.append((r, c))
        if (r, c) == start:
            return path


def _planner(tree, trials_per_block: int):
    def plan(grid: Grid, start: Cell) -> list[Cell]:
        graph = coarse_graph(grid, start)
        if not graph:
            return [start]
        parent = tree(graph)
        if trials_per_block:
            parent = exchange(graph, parent, trials_per_block * len(graph))
        return tour(graph, parent, start)
    return plan


# Các biến thể cho ablation. Ngân sách tính theo số lần thử trên mỗi siêu ô.
plan_dfs = _planner(dfs_tree, 0)
plan_dfs_x1 = _planner(dfs_tree, 1)
plan_dfs_x5 = _planner(dfs_tree, 5)
plan_dfs_x20 = _planner(dfs_tree, 20)
plan_line = _planner(line_tree, 0)
plan_line_x5 = _planner(line_tree, 5)
plan = plan_line_x20 = _planner(line_tree, 20)
