import random
import unittest
from pathlib import Path

import ba_star
import stc
import wavefront
from ccpp.cases import load_cases
from ccpp.evaluate import measure_path
from ccpp.exact import solve_exact
from ccpp.grid import Grid

MANIFESTS = Path(__file__).resolve().parent.parent / "manifests"
FULL = {"Wavefront": wavefront.plan, "BA*": ba_star.plan}


def random_grid(rng, rows=9, cols=11, walls=0.3):
    grid = [["#" if rng.random() < walls else "." for _ in range(cols)] for _ in range(rows)]
    grid[4][5] = "."
    return Grid(tuple(map("".join, grid)))


class PlannerTests(unittest.TestCase):
    def test_wavefront_and_ba_star_cover_everything_reachable(self):
        rng = random.Random(7)
        for i in range(300):
            grid = random_grid(rng, walls=0.1 + 0.4 * (i % 5) / 4)
            for name, plan in FULL.items():
                with self.subTest(name=name, rows=grid.rows):
                    self.assertTrue(measure_path(grid, (4, 5), plan(grid, (4, 5))).complete)

    def test_partial_block_maps_separate_stc_from_the_others(self):
        for case in load_cases(MANIFESTS / "partial_block.json"):
            with self.subTest(case=case.name):
                for plan in FULL.values():
                    self.assertTrue(measure_path(case.grid, case.start, plan(case.grid, case.start)).complete)
                self.assertFalse(measure_path(case.grid, case.start, stc.plan(case.grid, case.start)).complete)

    def test_never_cheaper_than_the_exact_solver(self):
        for case in load_cases(MANIFESTS / "tiny_exact.json"):
            optimum = solve_exact(case.grid, case.start, 1).cost
            for name, plan in FULL.items():
                with self.subTest(case=case.name, name=name):
                    self.assertGreaterEqual(measure_path(case.grid, case.start, plan(case.grid, case.start)).cost(1), optimum)

    def test_narrow_door_between_two_rooms(self):
        # Hai phòng 4x4. measure_path báo lỗi nếu đường đi va vào tường.
        narrow = Grid(("....##....", "..........", "....##....", "....##...."))
        wide = Grid(("..........", "..........", "....##....", "....##...."))
        for grid in (narrow, wide):
            for start in ((0, 0), (3, 9)):
                for name, plan in FULL.items():
                    with self.subTest(name=name, rows=grid.rows, start=start):
                        self.assertTrue(measure_path(grid, start, plan(grid, start)).complete)
        # STC đi trên siêu ô 2x2: kẹt ở phòng đầu khi cửa rộng 1 ô, qua được khi cửa rộng 2 ô.
        self.assertEqual(measure_path(narrow, (0, 0), stc.plan(narrow, (0, 0))).unique_cells, 16)
        self.assertTrue(measure_path(wide, (0, 0), stc.plan(wide, (0, 0))).complete)

    def test_wavefront_rejects_invalid_start(self):
        grid = Grid(("#.", ".."))
        for start in ((0, 0), (-1, 0), (5, 5)):
            with self.subTest(start=start), self.assertRaisesRegex(ValueError, "Start is outside"):
                wavefront.plan(grid, start)

    def test_single_cell(self):
        for plan in (stc.plan, *FULL.values()):
            self.assertEqual(plan(Grid((".",)), (0, 0)), [(0, 0)])

    def test_open_room_sweep_is_a_plain_zigzag(self):
        grid = Grid(("....",) * 4)
        self.assertEqual(ba_star.plan(grid, (3, 0))[:9],
                         [(3, 0), (2, 0), (1, 0), (0, 0), (0, 1), (1, 1), (2, 1), (3, 1), (3, 2)])

    def test_backtracking_fallback(self):
        # Sau khi phủ hàng trên, ô giữa (1, 1) không thỏa điều kiện điểm quay lui dù hàng dưới còn trống.
        grid = Grid(("...", "#.#", "..."))
        self.assertFalse(ba_star.is_backtracking_point((1, 1), {(2, 0), (2, 1), (2, 2)}))
        self.assertTrue(measure_path(grid, (1, 1), ba_star.plan(grid, (1, 1))).complete)

    def test_astar_matches_bfs_distance(self):
        rng = random.Random(9)
        for _ in range(100):
            grid = random_grid(rng)
            dist = wavefront.distance_field(grid, (4, 5))
            for goal in rng.sample(sorted(dist), min(5, len(dist))):
                self.assertEqual(len(ba_star.astar(grid, (4, 5), goal)), dist[goal])


if __name__ == "__main__":
    unittest.main()
