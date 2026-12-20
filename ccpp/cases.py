import json
from dataclasses import dataclass
from pathlib import Path
from random import Random

from .grid import Cell, Grid, read_movingai


@dataclass(frozen=True)
class Case:
    name: str
    family: str
    grid: Grid
    start: Cell
    provenance: str

    def __post_init__(self) -> None:
        if not self.grid.is_free(self.start):
            raise ValueError(f"{self.name}: start {self.start} must be free")


def load_cases(manifest: Path) -> list[Case]:
    records = json.loads(manifest.read_text(encoding="utf-8"))
    if not isinstance(records, list) or not records:
        raise ValueError("Manifest must be a non-empty list of cases")
    cases = []
    for record in records:
        if ("map" in record) == ("rows" in record):
            raise ValueError("Each case must have exactly one of 'map' and 'rows'")
        if "map" in record:
            grid = read_movingai(manifest.parent / record["map"])
            provenance = record["map"]
        else:
            grid = Grid(tuple(record["rows"]))
            provenance = "inline"
        if "crop" in record:
            grid = grid.crop(*record["crop"])
            provenance += f" crop {record['crop']}"
        if "refine" in record:
            factor = int(record["refine"])
            grid = grid.refine(factor)
            provenance += f" refine x{factor}"
        start = tuple(record["start"])
        if len(start) != 2 or any(type(value) is not int for value in start):
            raise ValueError("Case start must be [row, column] using zero-based integers")
        cases.append(Case(record["name"], record["family"], grid, start, provenance))
    if len({case.name for case in cases}) != len(cases):
        raise ValueError("Case names must be unique")
    return cases


def pilot_cases() -> list[Case]:
    cases = [
        Case("corridor-3", "tiny", Grid(("...",)), (0, 0), "synthetic"),
        Case("square-4", "tiny", Grid(("..", "..")), (0, 0), "synthetic"),
        Case("room-9", "tiny", Grid(("...", "...", "...")), (0, 0), "synthetic"),
        Case("narrow-door-9", "tiny", Grid(("..#..", ".....")), (0, 0), "synthetic"),
    ]
    for size in (16, 32, 64):
        cases.append(Case(f"room-{size}", "room", room(size), (1, 1), "synthetic"))
        cases.append(Case(f"maze-{size}", "maze", maze(size, seed=512 + size), (1, 1), "synthetic"))
    return cases


def room(size: int) -> Grid:
    center = size // 2
    doors = {size // 4, 3 * size // 4}
    return Grid(tuple(
        "".join(
            "#" if row in (0, size - 1) or col in (0, size - 1)
            or (row == center and col not in doors) or (col == center and row not in doors)
            else "." for col in range(size)
        ) for row in range(size)
    ))


def maze(size: int, seed: int) -> Grid:
    rng = Random(seed)
    rows = [["#"] * size for _ in range(size)]
    stack = [(1, 1)]
    rows[1][1] = "."
    while stack:
        row, col = stack[-1]
        candidates = [
            (nr, nc) for nr, nc in ((row - 2, col), (row, col + 2), (row + 2, col), (row, col - 2))
            if 0 < nr < size - 1 and 0 < nc < size - 1 and rows[nr][nc] == "#"
        ]
        if not candidates:
            stack.pop()
            continue
        next_row, next_col = rng.choice(candidates)
        rows[(row + next_row) // 2][(col + next_col) // 2] = "."
        rows[next_row][next_col] = "."
        stack.append((next_row, next_col))
    return Grid(tuple("".join(row) for row in rows))
