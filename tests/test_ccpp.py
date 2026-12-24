import json
import tempfile
import unittest
from itertools import product
from pathlib import Path

from ccpp.analyze import common_complete_cases, compute_exact_ablation, compute_scaling_slopes, compute_sensitivity, compute_wilcoxon_table
from ccpp.baseline import dfs_walk
from ccpp.cases import Case, load_cases, pilot_cases
from ccpp.evaluate import ExecutionModel, InvalidPath, measure_path
from ccpp.exact import MAX_EXACT_CELLS, solve_exact
from ccpp.grid import Grid
from ccpp.latex_tables import (
    render_exact_gap_table,
    render_main_benchmark_table,
    render_partial_block_table,
    render_wilcoxon_table,
)
from ccpp.plot_exact import render_exact_svg
from ccpp.plot_paths import planner_color, render_case_svg, vn
from ccpp.plot_runtime import chart
from ccpp.plot_sensitivity import render_sensitivity_svg
from ccpp.run import _measure_peak_memory_kb, benchmark, summarize, write_csv
from ccpp.stats import iqr, log_log_slope, mann_whitney_u, wilcoxon_signed_rank

REPO_ROOT = Path(__file__).resolve().parent.parent


class CoverageTests(unittest.TestCase):
    def test_exact_costs_checkable_by_hand(self):
        expected = [
            ((".",), 0, 0),
            (("..",), 4, 2),
            (("...",), 6, 4),
            (("..", ".."), 7, 4),
            (("....", "....", "....", "...."), 23, 16),
        ]
        for rows, weighted_cost, length in expected:
            grid = Grid(rows)
            with self.subTest(rows=rows):
                exact = solve_exact(grid, (0, 0), method="astar")
                self.assertEqual(exact.cost, weighted_cost)
                self.assertEqual(solve_exact(grid, (0, 0), turn_weight=0, method="astar").cost, length)
                metrics = measure_path(grid, (0, 0), exact.path)
                self.assertTrue(metrics.complete)
                self.assertEqual(metrics.cost(), weighted_cost)

    def test_exact_against_exhaustive_walks_and_dijkstra_on_small_grids(self):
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
            astar_res = solve_exact(grid, start, turn_weight=1, method="astar")
            dijk_res = solve_exact(grid, start, turn_weight=1, method="dijkstra")
            self.assertEqual(astar_res.cost, optimum, grid.rows)
            self.assertEqual(dijk_res.cost, optimum, grid.rows)

    def test_astar_matches_dijkstra_across_lambdas_and_reduces_expansions(self):
        grids = [
            Grid(("...", "...", "...")),
            Grid(("..#..", ".....")),
            Grid(("....", "....", "....")),
            Grid(("....", "....", "..##", "..##")),
        ]
        for grid in grids:
            for lam in (0, 1, 2, 5):
                with self.subTest(rows=grid.rows, lam=lam):
                    a = solve_exact(grid, (0, 0), turn_weight=lam, method="astar")
                    d = solve_exact(grid, (0, 0), turn_weight=lam, method="dijkstra")
                    self.assertEqual(a.cost, d.cost)
                    self.assertLess(a.expanded, d.expanded)
                    self.assertTrue(measure_path(grid, (0, 0), a.path).complete)

    def test_turns_overlap_execution_model_and_unreachable_cells(self):
        grid = Grid(("..#.",))
        path = ((0, 0), (0, 1), (0, 0), (0, 1), (0, 0))
        metrics = measure_path(grid, (0, 0), path)
        self.assertTrue(metrics.complete)
        self.assertEqual(metrics.reachable_cells, 2)
        self.assertEqual(metrics.turns_90, 6)
        self.assertEqual(metrics.overlap_ratio, 0.5)
        model = ExecutionModel(move_time_s=0.5, turn_time_s=1.0, move_energy_j=1.0, turn_energy_j=2.0)
        self.assertAlmostEqual(metrics.completion_time(model), 4 * 0.5 + 6 * 1.0)
        self.assertAlmostEqual(metrics.energy(model), 4 * 1.0 + 6 * 2.0)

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
            (start, (-1, 0), start),
            (start, (0, 1.0), start),
        ):
            with self.subTest(path=path), self.assertRaises(InvalidPath):
                measure_path(grid, start, path)

    def test_path_leaving_the_map_is_rejected(self):
        grid = Grid(("..", ".."))
        # Tọa độ âm: rows[-1] trong Python vẫn đọc được hàng cuối, nên phải bị chặn riêng.
        for outside in ((-1, 0), (0, -1), (2, 0), (0, 2)):
            with self.subTest(outside=outside), self.assertRaisesRegex(InvalidPath, "leaves the map"):
                measure_path(grid, (0, 0), ((0, 0), outside, (0, 0)))

    def test_start_on_wall_or_outside_is_rejected(self):
        grid = Grid(("#.", ".."))
        for start in ((0, 0), (-1, 0), (2, 0)):
            with self.subTest(start=start), self.assertRaisesRegex(InvalidPath, "Start is outside"):
                measure_path(grid, start, (start,))

    def test_non_integer_steps_are_rejected(self):
        grid = Grid(("..",))
        for step in ((0, 1.0), (0, "1"), (0, True), [0, 1], (0, 1, 0), None):
            with self.subTest(step=step), self.assertRaisesRegex(InvalidPath, "integer"):
                measure_path(grid, (0, 0), ((0, 0), step, (0, 0)))

    def test_diagonal_move_between_free_cells_is_rejected(self):
        with self.assertRaisesRegex(InvalidPath, "four-neighbor"):
            measure_path(Grid(("..", "..")), (0, 0), ((0, 0), (1, 1), (0, 0)))

    def test_right_angle_counts_one_turn(self):
        # Đông, Nam (rẽ 90° = 1), Bắc (quay đầu = 2), Tây (rẽ 90° = 1).
        path = ((0, 0), (0, 1), (1, 1), (0, 1), (0, 0))
        metrics = measure_path(Grid(("..", "#.")), (0, 0), path)
        self.assertEqual(metrics.turns_90, 4)
        # Vòng 2x2: ba góc 90°, không tính hướng xuất phát.
        loop = ((0, 0), (0, 1), (1, 1), (1, 0), (0, 0))
        self.assertEqual(measure_path(Grid(("..", "..")), (0, 0), loop).turns_90, 3)

    def test_exact_solver_size_limit(self):
        with self.assertRaisesRegex(ValueError, f"at most {MAX_EXACT_CELLS}"):
            solve_exact(Grid(("." * (MAX_EXACT_CELLS + 1),)), (0, 0))

    def test_movingai_map_relative_crop_and_refine(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            (base / "tiny.map").write_text("type octile\nheight 2\nwidth 3\nmap\n.@G\nSOT\n")
            manifest = base / "cases.json"
            manifest.write_text(
                '[{"name":"test","family":"room","map":"tiny.map","crop":[0,0,2,2],"refine":2,"start":[0,0]}]'
            )
            case = load_cases(manifest)[0]
            self.assertEqual(case.grid.rows, ("..##", "..##", "..##", "..##"))
            self.assertEqual(case.start, (0, 0))
            self.assertIn("refine x2", case.provenance)

    def test_runner_keeps_partial_and_error_out_of_gap_and_tracks_memory(self):
        case = Case("test", "tiny", Grid(("..", "..")), (0, 0), "synthetic")
        runs, paths = benchmark(
            [case],
            {"DFS": dfs_walk, "Partial": lambda _, start: [start], "Invalid": lambda _, __: []},
            repeats=2,
            seed=7,
            turn_weight=1,
            export_paths=True,
            measure_memory=True,
            exact_method="both",
        )
        statuses = [row["status"] for row in runs]
        self.assertEqual(statuses, ["complete", "complete", "partial", "partial", "error", "error"])
        self.assertGreater(runs[0]["optimality_gap_pct"], 0)
        self.assertIsNotNone(runs[0]["peak_memory_kb"])
        self.assertIsNotNone(runs[0]["completion_time_s"])
        self.assertIsNotNone(runs[0]["energy_j"])
        self.assertEqual(runs[0]["exact_method"], "astar")
        self.assertIsNotNone(runs[0]["dijkstra_expanded"])
        self.assertIsNone(runs[2]["optimality_gap_pct"])
        summary = summarize(runs)
        self.assertIsNone(summary[1]["median_turns_90"])
        self.assertEqual(summary[2]["errors"], 2)
        svg = render_case_svg(paths)
        self.assertIn("<svg", svg)
        self.assertIn("Exact A* (tối ưu)", svg)

    def test_repeats_are_interleaved_across_cases_but_reported_in_case_order(self):
        cases = [Case(name, "tiny", Grid(("." * size,)), (0, 0), "synthetic") for name, size in (("a", 2), ("b", 3))]
        calls = []
        planner = lambda grid, start: calls.append(grid.width) or dfs_walk(grid, start)
        runs, _ = benchmark(cases, {"DFS": planner}, 3, 7, 1, False, measure_memory=False, exact_method="none")
        self.assertEqual(calls, [2, 3] * 3)
        self.assertEqual([(r["case"], r["trial"], r["seed"]) for r in runs],
                         [("a", 1, 7), ("a", 2, 8), ("a", 3, 9), ("b", 1, 10), ("b", 2, 11), ("b", 3, 12)])

    def test_peak_memory_does_not_depend_on_earlier_runs(self):
        planner = lambda grid, start: [(i, i) for i in range(1000)]
        grid = Grid((".",))
        first = _measure_peak_memory_kb(planner, grid, (0, 0), 1)
        reuse = [(i, i) for i in range(2000)]
        del reuse  # Để lại 2000 tuple trong free list.
        self.assertAlmostEqual(_measure_peak_memory_kb(planner, grid, (0, 0), 1), first, delta=5)

    def test_pilot_is_repeatable_and_all_cases_valid(self):
        first, _ = benchmark(pilot_cases(), {"DFS": dfs_walk}, 1, 7, 1, False, measure_memory=False)
        second, _ = benchmark(pilot_cases(), {"DFS": dfs_walk}, 1, 7, 1, False, measure_memory=False)
        for run in first + second:
            run.pop("runtime_ms")
            run.pop("exact_runtime_ms")
        self.assertEqual(first, second)
        self.assertTrue(all(row["status"] == "complete" for row in first))

    def test_stats_wilcoxon_mann_whitney_iqr_and_scaling(self):
        self.assertAlmostEqual(iqr([1.0, 2.0, 3.0, 4.0, 5.0]), 2.0)
        # Exact Wilcoxon: 6 strictly positive differences -> W = 0, exact two-sided p = 2 / 64 = 0.03125
        res = wilcoxon_signed_rank([10, 12, 14, 16, 18, 20], [9, 10, 11, 12, 13, 14])
        self.assertEqual(res.method, "exact")
        self.assertAlmostEqual(res.p_value, 2.0 / 64.0, places=6)
        self.assertAlmostEqual(res.effect_size_r, 1.0)

        # Normal approximation branch (n > 20)
        xs = [float(i + 2) for i in range(25)]
        ys = [float(i) for i in range(25)]
        res_large = wilcoxon_signed_rank(xs, ys)
        self.assertEqual(res_large.method, "normal_approx")
        self.assertLess(res_large.p_value, 1e-4)

        mw = mann_whitney_u([10, 11, 12, 13, 14], [1, 2, 3, 4, 5])
        self.assertEqual(mw.u_statistic, 0.0)
        self.assertLess(mw.p_value, 0.02)

        fit = log_log_slope([10.0, 100.0, 1000.0], [2 * 10**1.5, 2 * 100**1.5, 2 * 1000**1.5])
        self.assertIsNotNone(fit)
        self.assertAlmostEqual(fit.slope, 1.5, places=6)
        self.assertAlmostEqual(fit.r_squared, 1.0, places=6)

    def test_sensitivity_crossover_and_runtime_chart(self):
        # Planner A: shorter steps (100) but more turns (40); Planner B: longer steps (120) but fewer turns (20)
        # Equal cost at lambda* = (120 - 100) / (40 - 20) = 1.0
        rows = [
            {
                "case": "c1", "family": "room", "reachable_cells": "100", "planner": "A",
                "trials": "1", "complete": "1", "median_steps": "100", "median_turns_90": "40",
                "median_completion_time_s": "140", "median_energy_j": "160", "median_overlap_pct": "5",
                "median_runtime_ms": "1.0", "peak_memory_kb": "10", "optimal_cost": "100",
                "exact_method": "astar", "exact_expanded": "10", "exact_runtime_ms": "0.5",
                "dijkstra_expanded": "100", "dijkstra_runtime_ms": "2.0",
            },
            {
                "case": "c1", "family": "room", "reachable_cells": "100", "planner": "B",
                "trials": "1", "complete": "1", "median_steps": "120", "median_turns_90": "20",
                "median_completion_time_s": "140", "median_energy_j": "150", "median_overlap_pct": "10",
                "median_runtime_ms": "2.0", "peak_memory_kb": "12", "optimal_cost": "100",
                "exact_method": "astar", "exact_expanded": "10", "exact_runtime_ms": "0.5",
                "dijkstra_expanded": "100", "dijkstra_runtime_ms": "2.0",
            },
            {
                "case": "c2", "family": "room", "reachable_cells": "400", "planner": "A",
                "trials": "1", "complete": "1", "median_steps": "400", "median_turns_90": "160",
                "median_completion_time_s": "560", "median_energy_j": "640", "median_overlap_pct": "5",
                "median_runtime_ms": "4.0", "peak_memory_kb": "20", "optimal_cost": "",
                "exact_method": "", "exact_expanded": "", "exact_runtime_ms": "",
                "dijkstra_expanded": "", "dijkstra_runtime_ms": "",
            },
            {
                "case": "c2", "family": "room", "reachable_cells": "400", "planner": "B",
                "trials": "1", "complete": "1", "median_steps": "480", "median_turns_90": "80",
                "median_completion_time_s": "560", "median_energy_j": "600", "median_overlap_pct": "10",
                "median_runtime_ms": "8.0", "peak_memory_kb": "24", "optimal_cost": "",
                "exact_method": "", "exact_expanded": "", "exact_runtime_ms": "",
                "dijkstra_expanded": "", "dijkstra_runtime_ms": "",
            },
        ]
        sens, crossovers = compute_sensitivity(rows, (0.0, 1.0, 2.0))
        self.assertEqual(len(crossovers), 1)
        self.assertAlmostEqual(crossovers[0]["crossover_lambda"], 1.0)
        self.assertEqual(crossovers[0]["better_below_lambda"], "A")
        self.assertEqual(crossovers[0]["better_above_lambda"], "B")
        self.assertEqual(len(sens), 6)
        self.assertGreater(len(compute_wilcoxon_table(rows)), 0)
        slopes = compute_scaling_slopes(rows)
        self.assertAlmostEqual(slopes[0]["empirical_slope"], 1.0, places=3)
        exact_tbl = compute_exact_ablation(rows)
        self.assertEqual(exact_tbl[0]["expansion_reduction_x"], 10.0)

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            csv_path = tmp_path / "summary.csv"
            sens_path = tmp_path / "sensitivity_lambda.csv"
            cross_path = tmp_path / "crossovers.csv"
            exact_path = tmp_path / "exact_ablation.csv"
            wil_path = tmp_path / "stats_wilcoxon.csv"
            write_csv(csv_path, rows)
            write_csv(sens_path, sens)
            write_csv(cross_path, crossovers)
            write_csv(exact_path, exact_tbl)
            write_csv(wil_path, compute_wilcoxon_table(rows))
            svg = chart(csv_path)
            self.assertIn("b = 1,00", svg)
            sens_svg = render_sensitivity_svg(sens_path, cross_path)
            self.assertIn("λ*=1.00", sens_svg)
            self.assertEqual(planner_color("STC đổi cạnh (x20)"), planner_color("STC-DFS"))
            self.assertEqual([vn(v) for v in (0.5, 10000, 7)], ["0,5", "10.000", "7"])
            exact_svg = render_exact_svg(exact_path)
            self.assertIn("10,0×", exact_svg)
            self.assertIn(r"\begin{table}", render_main_benchmark_table(csv_path))
            self.assertIn(r"\begin{table}", render_wilcoxon_table(wil_path))
            self.assertIn(r"\begin{table}", render_partial_block_table(csv_path))
            self.assertIn(r"\begin{table}", render_exact_gap_table(csv_path))
            # Hai dấu gạch chéo trước % thành xuống dòng + comment, nuốt mất dấu } của caption.
            self.assertNotIn(r"\\%", render_exact_gap_table(csv_path))

    def test_bundled_movingai_manifests_load_and_have_disjoint_splits(self):
        manifests = REPO_ROOT / "manifests"
        if not manifests.exists():
            self.skipTest("Manifests directory not present")
        tiny = load_cases(manifests / "tiny_exact.json")
        tuning = load_cases(manifests / "tuning.json")
        report = load_cases(manifests / "report.json")
        partial = load_cases(manifests / "partial_block.json")
        self.assertEqual(len(tiny), 10)
        self.assertEqual(len(tuning), 6)
        self.assertEqual(len(report), 30)
        self.assertEqual(len(partial), 6)
        self.assertEqual(len(load_cases(manifests / "unrefined.json")), 30)

        tuning_raw = json.loads((manifests / "tuning.json").read_text(encoding="utf-8"))
        report_raw = json.loads((manifests / "report.json").read_text(encoding="utf-8"))
        tuning_maps = {item["map"] for item in tuning_raw}
        report_maps = {item["map"] for item in report_raw}
        self.assertTrue(tuning_maps.isdisjoint(report_maps), "Tuning and report source maps must not overlap")

    def test_unrefined_windows_do_not_overlap(self):
        items = json.loads((REPO_ROOT / "manifests" / "unrefined.json").read_text(encoding="utf-8"))
        for i, a in enumerate(items):
            for b in items[:i]:
                (r1, c1, h1, w1), (r2, c2, h2, w2) = a["crop"], b["crop"]
                apart = r1 + h1 <= r2 or r2 + h2 <= r1 or c1 + w1 <= c2 or c2 + w2 <= c1
                self.assertTrue(a["map"] != b["map"] or apart, (a["name"], b["name"]))

    def test_common_cases_are_not_duplicated_after_a_partial_planner(self):
        rows = [{"case": "m", "planner": p, "trials": "1", "complete": c} for p, c in (("S", "0"), ("A", "1"), ("B", "1"))]
        self.assertEqual(common_complete_cases(rows, ["A", "B"]), ["m"])

    def test_planner_without_full_coverage_does_not_hide_the_others(self):
        case = Case("test", "room", Grid(("..", "..")), (0, 0), "synthetic")
        runs, _ = benchmark([case], {"Full": dfs_walk, "Partial": lambda _, start: [start]}, repeats=1, seed=7,
                            turn_weight=1, export_paths=False)
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "summary.csv"
            write_csv(path, summarize(runs))
            table = render_main_benchmark_table(path).splitlines()
        full, partial = (next(line for line in table if f"& {name} &" in line) for name in ("Full", "Partial"))
        self.assertIn("1/1 & 100,0 & 6", full)
        self.assertIn("0/1 & 25,0 & ---", partial)


if __name__ == "__main__":
    unittest.main()
