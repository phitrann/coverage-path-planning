import tempfile
import unittest
from itertools import product
from pathlib import Path

from ccpp.baseline import dfs_walk
from ccpp.cases import Case, load_cases, pilot_cases
from ccpp.evaluate import InvalidPath, measure_path
from ccpp.exact import solve_exact
from ccpp.grid import Grid
from ccpp.run import benchmark, summarize


class CoverageTests(unittest.TestCase):
    def test_exact_costs_checkable_by_hand(self):
        expected = [
            ((".",), 0, 0),
            (("..",), 4, 2),
            (("...",), 6, 4),
            (("..", ".."), 7, 4),
        ]
        for rows, weighted_cost, length in expected:
            grid = Grid(rows)
            with self.subTest(rows=rows):
                exact = solve_exact(grid, (0, 0))
                self.assertEqual(exact.cost, weighted_cost)
                self.assertEqual(solve_exact(grid, (0, 0), turn_weight=0).cost, length)
                metrics = measure_path(grid, (0, 0), exact.path)
                self.assertTrue(metrics.complete)
                self.assertEqual(metrics.cost(), weighted_cost)

    def test_exact_against_exhaustive_walks_on_small_grids(self):
        start = (0, 0)
        for bits in product(".#", repeat=5):
            tiles = (".", *bits)
            grid = Grid(("".join(tiles[:3]), "".join(tiles[3:])))
            reachable = grid.reachable(start)
            reference = dfs_walk(grid, start)
            reference_cost = measure_path(grid, start, reference).cost()
            pending = [(start, None, {start}, 0)]
            optimum = reference_cost
            while pending:
                position, direction, seen, cost = pending.pop()
                if cost >= optimum:
                    continue
                if position == start and seen == reachable:
                    optimum = cost
                    continue
                for cell in grid.neighbors(position):
                    movement = (cell[0] - position[0], cell[1] - position[1])
                    turns = 0
                    if direction is not None:
                        dot = direction[0] * movement[0] + direction[1] * movement[1]
                        turns = 1 - dot
                    pending.append((cell, movement, seen | {cell}, cost + 1 + turns))
            self.assertEqual(solve_exact(grid, start).cost, optimum, grid.rows)

    def test_turns_overlap_and_unreachable_cells(self):
        grid = Grid(("..#.",))
        path = ((0, 0), (0, 1), (0, 0), (0, 1), (0, 0))
        metrics = measure_path(grid, (0, 0), path)
        self.assertTrue(metrics.complete)
        self.assertEqual(metrics.reachable_cells, 2)
        self.assertEqual(metrics.turns_90, 6)
        self.assertEqual(metrics.overlap_ratio, 0.5)

    def test_invalid_paths(self):
        grid = Grid(("...", ".#.", "..."))
        start = (0, 0)
        for path in (
            (),
            ((0, 1), start),
            (start, (0, 1)),
            (start, (1, 1), start),
            (start, (0, 2), start),
            (start, start),
        ):
            with self.subTest(path=path), self.assertRaises(InvalidPath):
                measure_path(grid, start, path)

    def test_exact_solver_size_limit(self):
        with self.assertRaisesRegex(ValueError, "at most 12"):
            solve_exact(Grid(("." * 13,)), (0, 0))

    def test_movingai_map_and_relative_crop(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            (base / "tiny.map").write_text("type octile\nheight 2\nwidth 3\nmap\n.@G\nSOT\n")
            manifest = base / "cases.json"
            manifest.write_text(
                '[{"name":"test","family":"room","map":"tiny.map","crop":[0,0,2,2],"start":[0,0]}]'
            )
            case = load_cases(manifest)[0]
            self.assertEqual(case.grid.rows, (".#", ".#"))
            self.assertEqual(case.start, (0, 0))

    def test_runner_keeps_partial_and_error_out_of_gap(self):
        case = Case("test", "tiny", Grid(("..", "..")), (0, 0), "synthetic")
        runs, _ = benchmark(
            [case],
            {"DFS": dfs_walk, "Partial": lambda _, start: [start], "Invalid": lambda _, __: []},
            repeats=1, seed=7, turn_weight=1, export_paths=False,
        )
        self.assertEqual([row["status"] for row in runs], ["complete", "partial", "error"])
        self.assertGreater(runs[0]["optimality_gap_pct"], 0)
        self.assertIsNone(runs[1]["optimality_gap_pct"])
        self.assertIsNone(summarize(runs)[1]["median_turns_90"])
        self.assertEqual(summarize(runs)[2]["errors"], 1)

    def test_pilot_is_repeatable_and_all_cases_valid(self):
        first, _ = benchmark(pilot_cases(), {"DFS": dfs_walk}, 1, 7, 1, False)
        second, _ = benchmark(pilot_cases(), {"DFS": dfs_walk}, 1, 7, 1, False)
        for run in first + second:
            run.pop("runtime_ms")
        self.assertEqual(first, second)
        self.assertTrue(all(row["status"] == "complete" for row in first))


if __name__ == "__main__":
    unittest.main()
