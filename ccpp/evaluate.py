from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from .grid import Cell, DIRECTIONS, Grid


class InvalidPath(ValueError):
    """A planner returned a path outside the shared experiment contract."""


@dataclass(frozen=True)
class ExecutionModel:
    """Linear kinematic time and energy model for 4-neighbor grid coverage.

    Completion time: T_exec = steps * move_time_s + turns_90 * turn_time_s
    Energy:          E      = steps * move_energy_j + turns_90 * turn_energy_j
    """

    move_time_s: float = 1.0
    turn_time_s: float = 1.0
    move_energy_j: float = 1.0
    turn_energy_j: float = 1.5

    def __post_init__(self) -> None:
        if any(
            value < 0
            for value in (self.move_time_s, self.turn_time_s, self.move_energy_j, self.turn_energy_j)
        ):
            raise ValueError("Execution model parameters must be non-negative")

    def completion_time(self, steps: int, turns_90: int) -> float:
        return steps * self.move_time_s + turns_90 * self.turn_time_s

    def energy(self, steps: int, turns_90: int) -> float:
        return steps * self.move_energy_j + turns_90 * self.turn_energy_j


DEFAULT_EXECUTION_MODEL = ExecutionModel()


@dataclass(frozen=True)
class PathMetrics:
    reachable_cells: int
    unique_cells: int
    steps: int
    turns_90: int
    overlap_ratio: float
    coverage_ratio: float

    @property
    def complete(self) -> bool:
        return self.unique_cells == self.reachable_cells

    def cost(self, turn_weight: int | float = 1) -> int | float:
        return self.steps + turn_weight * self.turns_90

    def completion_time(self, model: ExecutionModel = DEFAULT_EXECUTION_MODEL) -> float:
        return model.completion_time(self.steps, self.turns_90)

    def energy(self, model: ExecutionModel = DEFAULT_EXECUTION_MODEL) -> float:
        return model.energy(self.steps, self.turns_90)


def turn_units(previous: int, current: int) -> int:
    if previous == -1:
        return 0
    clockwise = (current - previous) % 4
    return min(clockwise, 4 - clockwise)


def measure_path(
    grid: Grid, start: Cell, path: Sequence[Cell], reachable: set[Cell] | None = None
) -> PathMetrics:
    if not grid.is_free(start):
        raise InvalidPath(f"Start is outside free space: {start}")
    if not path or path[0] != start:
        raise InvalidPath("Path must start at the specified cell")
    for index, cell in enumerate(path):
        if not isinstance(cell, tuple) or len(cell) != 2 or any(type(value) is not int for value in cell):
            raise InvalidPath(f"Step {index} must be an integer (row, col) tuple")
        if not grid.is_free(cell):
            raise InvalidPath(f"Step {index} enters a wall or leaves the map: {cell}")
    if path[-1] != start:
        raise InvalidPath("Path must return to the start")

    heading = -1
    turns = 0
    for previous, current in zip(path, path[1:]):
        movement = (current[0] - previous[0], current[1] - previous[1])
        if movement not in DIRECTIONS:
            raise InvalidPath(f"Expected a four-neighbor move: {previous} -> {current}")
        next_heading = DIRECTIONS.index(movement)
        turns += turn_units(heading, next_heading)
        heading = next_heading

    visits = path[:-1] if len(path) > 1 else path
    unique_cells = len(set(visits))
    reachable_cells = len(grid.reachable(start) if reachable is None else reachable)
    return PathMetrics(
        reachable_cells=reachable_cells,
        unique_cells=unique_cells,
        steps=len(path) - 1,
        turns_90=turns,
        overlap_ratio=(len(visits) - unique_cells) / len(visits),
        coverage_ratio=unique_cells / reachable_cells,
    )
