from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

Cell = tuple[int, int]
DIRECTIONS: tuple[Cell, ...] = ((-1, 0), (0, 1), (1, 0), (0, -1))


@dataclass(frozen=True)
class Grid:
    rows: tuple[str, ...]

    def __post_init__(self) -> None:
        if not self.rows or not self.rows[0]:
            raise ValueError("Grid is empty")
        if any(len(row) != self.width for row in self.rows):
            raise ValueError("Grid must be rectangular")
        if any(tile not in ".#" for row in self.rows for tile in row):
            raise ValueError("Grid accepts only '.' and '#'")

    @property
    def height(self) -> int:
        return len(self.rows)

    @property
    def width(self) -> int:
        return len(self.rows[0])

    def is_free(self, cell: Cell) -> bool:
        row, col = cell
        return 0 <= row < self.height and 0 <= col < self.width and self.rows[row][col] == "."

    def neighbors(self, cell: Cell) -> Iterator[Cell]:
        for delta_row, delta_col in DIRECTIONS:
            neighbor = (cell[0] + delta_row, cell[1] + delta_col)
            if self.is_free(neighbor):
                yield neighbor

    def reachable(self, start: Cell) -> set[Cell]:
        if not self.is_free(start):
            raise ValueError(f"Start is outside free space: {start}")
        seen = {start}
        queue = deque([start])
        while queue:
            for neighbor in self.neighbors(queue.popleft()):
                if neighbor not in seen:
                    seen.add(neighbor)
                    queue.append(neighbor)
        return seen

    def crop(self, top: int, left: int, height: int, width: int) -> "Grid":
        if not (0 <= top < top + height <= self.height and 0 <= left < left + width <= self.width):
            raise ValueError("Crop must fit inside the source map")
        return Grid(tuple(row[left:left + width] for row in self.rows[top:top + height]))

    def refine(self, factor: int) -> "Grid":
        """Subdivide each cell into a factor x factor block of identical tiles."""
        if factor < 1:
            raise ValueError("Refinement factor must be >= 1")
        if factor == 1:
            return self
        expanded: list[str] = []
        for row in self.rows:
            wide = "".join(tile * factor for tile in row)
            expanded.extend([wide] * factor)
        return Grid(tuple(expanded))


def read_movingai(path: Path) -> Grid:
    lines = path.read_text(encoding="ascii").splitlines()
    if len(lines) < 5 or lines[0] != "type octile" or lines[3] != "map":
        raise ValueError(f"Invalid MovingAI header: {path}")
    height_key, height = lines[1].split()
    width_key, width = lines[2].split()
    if (height_key, width_key) != ("height", "width"):
        raise ValueError(f"Missing height or width: {path}")
    terrain = lines[4:]
    if len(terrain) != int(height) or any(len(row) != int(width) for row in terrain):
        raise ValueError(f"Map dimensions do not match header: {path}")

    translation = str.maketrans({".": ".", "G": ".", "S": ".", "@": "#", "O": "#", "T": "#"})
    try:
        return Grid(tuple(row.translate(translation) for row in terrain))
    except ValueError as error:
        raise ValueError(f"Unsupported terrain in binary coverage map: {path}") from error
