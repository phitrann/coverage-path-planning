from bisect import bisect_right
from pathlib import Path
from time import perf_counter

import ba_star
import stc
import wavefront
from ccpp.cases import Case, load_cases
from ccpp.evaluate import measure_path, turn_units
from ccpp.grid import DIRECTIONS, Grid
from report.make_figs import BA_ROWS

ROOT = Path(__file__).resolve().parents[1]
PLANNERS = [('STC', stc.plan), ('Wavefront', wavefront.plan), ('BA*', ba_star.plan)]


def scenarios():
    cases = {c.name: c for file in ('report', 'partial_block')
             for c in load_cases(ROOT / 'manifests' / (file + '.json'))}
    first = [cases.pop(name) for name in ('room-32-01', 'raw-8room-32', 'maze-32-01')]
    return first + [Case('BA* 6x8', 'trace', Grid(BA_ROWS), (5, 0), 'report'),
                    Case('Fallback 3x3', 'trace', Grid(('...', '#.#', '...')), (1, 1), 'test'),
                    *cases.values()]


class Track:
    """Index the real planner path by motion time, not rendering frames."""
    def __init__(self, case, label, planner, trace=None):
        self.label = label
        before = perf_counter()
        self.path = (planner(case.grid, case.start) if trace is None else
                     planner(case.grid, case.start, trace=trace))
        self.ms = (perf_counter() - before) * 1000
        self.metrics = measure_path(case.grid, case.start, self.path)
        self.times, self.count = [0], [1]
        self.first = {case.start: 0}
        prev = -1
        for i, (a, b) in enumerate(zip(self.path, self.path[1:]), 1):
            direction = DIRECTIONS.index((b[0]-a[0], b[1]-a[1]))
            self.times.append(self.times[-1] + 1 + turn_units(prev, direction))
            prev = direction
            self.first.setdefault(b, i)
            self.count.append(len(self.first))
        assert self.times[-1] == self.metrics.cost()

    def overlap(self, i):
        visits = max(1, i + 1 - int(i == len(self.path)-1))
        return 1 - self.count[i] / visits


class Simulation:
    def __init__(self, case):
        self.case = case
        self.reachable = case.grid.reachable(case.start)
        self.events = []
        if case.family == 'trace':
            step = 0

            def record(phase, **info):
                nonlocal step
                step += int('cell' in info)
                self.events.append((phase, step, info))

            record('start')
            self.tracks = [Track(case, 'BA*', ba_star.plan, record)]
            self.end = len(self.events) - 1
            self.timeline = list(range(self.end+1))
        else:
            self.tracks = [Track(case, label, plan) for label, plan in PLANNERS]
            self.timeline = sorted({t for track in self.tracks for t in track.times})
            self.end = self.timeline[-1]
        self.time = 0.0
        self.playing = False
        self.speed = 1.0

    @property
    def event(self):
        return self.events[int(self.time)] if self.events else None

    def index(self, track):
        return self.event[1] if self.events else bisect_right(track.times, self.time)-1

    def seek(self, t):
        self.time = min(self.end, max(0, t))
        self.playing = False

    def step(self, delta):
        j = bisect_right(self.timeline, self.time) - 1
        self.seek(self.timeline[max(0, min(len(self.timeline)-1, j+delta))])

    def next_phase(self):
        if not self.events:
            return
        for j in range(int(self.time)+1, self.end+1):
            if self.events[j][0] != self.event[0]:
                self.seek(j)
                break

    def jump_to(self, phase):
        self.seek(next(j for j,event in enumerate(self.events) if event[0] == phase))

    def toggle(self):
        if self.time >= self.end:
            self.time = 0
        self.playing = not self.playing

    def advance(self, seconds):
        if self.playing:
            rate = 3 if self.events else self.end / 25
            self.time = min(self.end, self.time + seconds * rate * self.speed)
            if self.time >= self.end:
                self.playing = False