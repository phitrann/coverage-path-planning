import unittest
from collections import deque
from itertools import product

import ba_star
from ccpp.evaluate import measure_path
from ccpp.grid import Grid


def distances(grid, start):
    """BFS reference independent of Grid.reachable and the planner."""
    queue = deque([start])
    dist = {start: 0}
    while queue:
        u = queue.popleft()
        for v in grid.neighbors(u):
            if v not in dist:
                dist[v] = dist[u] + 1
                queue.append(v)
    return dist


class AStarTests(unittest.TestCase):
    def test_invalid_endpoints(self):
        grid = Grid((".#",))
        for invalid in ((0, 1), (-1, 0), (1, 0), (0, -1)):
            for start, goal in ((invalid, (0, 0)), ((0, 0), invalid), (invalid, invalid)):
                with self.subTest(start=start, goal=goal):
                    self.assertIsNone(ba_star.astar(grid, start, goal))

    def test_zero_length_and_strict_cutoff(self):
        grid = Grid((".",))
        self.assertEqual(ba_star.astar(grid, (0, 0), (0, 0)), [])
        self.assertIsNone(ba_star.astar(grid, (0, 0), (0, 0), 0))

    def test_detour_limit_uses_actual_distance(self):
        grid = Grid((".#.", ".#.", "..."))
        args = grid, (0, 0), (0, 2)
        for limit in (2, 5, 6):
            self.assertIsNone(ba_star.astar(*args, limit))
        self.assertEqual(ba_star.astar(*args, 7),
                         [(1, 0), (2, 0), (2, 1), (2, 2), (1, 2), (0, 2)])

    def test_disconnected_endpoints(self):
        self.assertIsNone(ba_star.astar(Grid((".#", "#.")), (0, 0), (1, 1)))

    def test_all_pairs_on_every_two_by_three_grid(self):
        for tiles in product('.#', repeat=6):
            grid = Grid((''.join(tiles[:3]), ''.join(tiles[3:])))
            cells = [divmod(i, 3) for i, tile in enumerate(tiles) if tile == '.']
            for start in cells:
                dist = distances(grid, start)
                for goal in cells:
                    with self.subTest(rows=grid.rows, start=start, goal=goal):
                        route = ba_star.astar(grid, start, goal)
                        if goal not in dist:
                            self.assertIsNone(route)
                            continue
                        self.assertEqual(len(route), dist[goal])
                        prev = start
                        for cell in route:
                            self.assertIn(cell, grid.neighbors(prev))
                            prev = cell
                        self.assertEqual(prev, goal)
                        self.assertIsNone(ba_star.astar(grid, start, goal, dist[goal]))
                        self.assertEqual(ba_star.astar(grid, start, goal, dist[goal] + 1), route)


class CoverageTests(unittest.TestCase):
    def check_tour(self, grid, start):
        path = ba_star.plan(grid, start)
        self.assertEqual(set(path), set(distances(grid, start)))
        self.assertTrue(measure_path(grid, start, path).complete)
        return path

    def test_all_three_by_three_grids_and_free_starts(self):
        for tiles in product('.#', repeat=9):
            grid = Grid(tuple(''.join(tiles[i:i + 3]) for i in range(0, 9, 3)))
            for i, tile in enumerate(tiles):
                if tile == '.':
                    with self.subTest(rows=grid.rows, start=divmod(i, 3)):
                        self.check_tour(grid, divmod(i, 3))

    def test_invalid_start(self):
        for start in ((0, 1), (-1, 0), (2, 0)):
            with self.assertRaises(ValueError):
                ba_star.plan(Grid((".#", "..")), start)

    def test_long_corridors(self):
        for grid in (Grid(("." * 1201,)), Grid((".",) * 1201)):
            path = self.check_tour(grid, (0, 0))
            self.assertEqual(len(path) - 1, 2400)
            self.assertEqual(path, path[::-1])

    def test_islands_and_diagonal_contacts(self):
        grid = Grid(("..#..", "..#..", "##.##", "..#.."))
        self.assertEqual(self.check_tour(grid, (2, 2)), [(2, 2)])
        self.check_tour(grid, (0, 4))

    def test_repeated_dead_ends_and_determinism(self):
        grid = Grid((".#" * 30 + ".",) * 4 + ("." * 61,))
        start = (4, 30)
        path = self.check_tour(grid, start)
        self.assertEqual(ba_star.plan(grid, start), path)
        # A tree has no alternative route around a branch: every edge is crossed twice here.
        self.assertEqual(len(path) - 1, 2 * (len(set(path)) - 1))