import random
import unittest
from pathlib import Path

import stc_turns as st
from ccpp.cases import load_cases
from ccpp.evaluate import measure_path, turn_units
from ccpp.grid import DIRECTIONS, Grid

MANIFESTS = Path(__file__).resolve().parent.parent / "manifests"
PLANNERS = [st.plan_dfs, st.plan_dfs_x5, st.plan_line, st.plan_line_x5]


def random_grid(rng, size=6):
    """Lưới siêu ô ngẫu nhiên phóng 2x2, trừ siêu ô (0, 0) luôn trống."""
    rows = ["".join("#" if rng.random() < 0.25 and (r, c) != (0, 0) else "." for c in range(size)) for r in range(size)]
    return Grid(tuple(rows)).refine(2)


class StcTurnsTests(unittest.TestCase):
    def test_visits_every_cell_exactly_once_on_refined_grids(self):
        rng = random.Random(1)
        for _ in range(200):
            grid = random_grid(rng)
            start = (rng.randrange(2), rng.randrange(2))
            for plan in PLANNERS:
                m = measure_path(grid, start, plan(grid, start))
                self.assertTrue(m.complete)
                self.assertEqual((m.steps, m.overlap_ratio), (m.reachable_cells, 0))

    def test_turn_formula_matches_the_real_path(self):
        rng = random.Random(2)
        for _ in range(200):
            grid = random_grid(rng)
            graph = st.coarse_graph(grid, (0, 0))
            for tree in (st.dfs_tree(graph), st.line_tree(graph), st.exchange(graph, st.dfs_tree(graph), 60, rng)):
                path = st.tour(graph, tree, (0, 0))
                head = [DIRECTIONS.index((b[0] - a[0], b[1] - a[1])) for a, b in zip(path, path[1:])]
                closing = turn_units(head[-1], head[0])
                self.assertEqual(st.tour_turns(st.masks(graph, tree)), measure_path(grid, (0, 0), path).turns_90 + closing)

    def test_exchange_never_adds_turns_and_improves_the_open_room(self):
        grid = Grid(("." * 16,) * 16)
        graph = st.coarse_graph(grid, (0, 0))
        tree = st.dfs_tree(graph)
        turns = [st.tour_turns(st.masks(graph, tree))]
        rng = random.Random(3)
        for _ in range(20):
            tree = st.exchange(graph, tree, 50, rng)
            turns.append(st.tour_turns(st.masks(graph, tree)))
        self.assertEqual(turns, sorted(turns, reverse=True))
        self.assertLess(turns[-1], turns[0])

    def test_partly_blocked_blocks_are_skipped(self):
        grid = Grid(("....", "...#"))
        m = measure_path(grid, (0, 0), st.plan(grid, (0, 0)))
        self.assertEqual((m.unique_cells, m.reachable_cells), (4, 7))
        self.assertEqual(st.plan(grid, (0, 2)), [(0, 2)])

    def test_report_maps_are_fully_covered(self):
        for case in load_cases(MANIFESTS / "report.json"):
            with self.subTest(case=case.name):
                self.assertTrue(measure_path(case.grid, case.start, st.plan_line(case.grid, case.start)).complete)


if __name__ == "__main__":
    unittest.main()
