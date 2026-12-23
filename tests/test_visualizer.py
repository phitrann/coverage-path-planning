import unittest

import ba_star
from visualizer.simulation import Simulation, scenarios


class SimulationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = scenarios()

    def test_compare_end_and_seek(self):
        for case in self.cases[:3]:
            sim = Simulation(case)
            sim.toggle()
            sim.advance(25.01)
            self.assertFalse(sim.playing)
            for tr in sim.tracks:
                i = sim.index(tr)
                self.assertEqual(i, tr.metrics.steps)
                self.assertEqual(tr.times[i]-i, tr.metrics.turns_90)
                self.assertAlmostEqual(tr.overlap(i), tr.metrics.overlap_ratio)
                self.assertEqual(tr.count[i], tr.metrics.unique_cells)
            sim.seek(0)
            sim.step(1)
            sim.step(-1)
            self.assertTrue(all(sim.index(tr)==0 for tr in sim.tracks))

    def test_trace_records_actual_moves(self):
        for case in self.cases[3:5]:
            sim = Simulation(case)
            path = [case.start] + [data['cell'] for _,_,data in sim.events if 'cell' in data]
            self.assertEqual(path, ba_star.plan(case.grid, case.start))
            for phase, index, data in sim.events:
                if phase == 'search':
                    self.assertFalse(data['expanded'] & data['frontier'])
                    self.assertIn(data['node'], data['expanded'])
                    self.assertNotEqual(path[index], data['goal'])
            sim.next_phase()
            sim.next_phase()
            self.assertEqual(sim.event[0], 'critical')
            sim.step(1)
            self.assertEqual(sim.event[0], 'candidates')
            if case.grid.width == 3:
                sim.jump_to('fallback')
                self.assertEqual(sim.event[:2], ('fallback', 4))
                self.assertEqual(sim.event[2]['candidates'], ((1, 1),))

    def test_stc_does_not_get_credit_for_unreachable_by_coarse_grid(self):
        sim = Simulation(self.cases[1])
        sim.seek(49)
        tr = sim.tracks[0]
        self.assertEqual(tr.count[sim.index(tr)], 36)
        self.assertEqual(len(sim.reachable), 806)
        self.assertFalse(tr.metrics.complete)