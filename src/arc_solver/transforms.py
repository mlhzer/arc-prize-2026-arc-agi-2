"""Eight explicit geometry transforms.

Names are coordinate rules, fixed before any decision-set evaluation:

- ``reflect_horizontal``: ``(r, c) -> (r, width - 1 - c)`` (left-right).
- ``reflect_vertical``: ``(r, c) -> (height - 1 - r, c)`` (top-bottom).
- ``rotate_90`` / ``rotate_180`` / ``rotate_270``: clockwise quarter turns.
- ``reflect_main_diagonal``: ``(r, c) -> (c, r)``.
- ``reflect_anti_diagonal``: ``(r, c) -> (width - 1 - c, height - 1 - r)``.

``rotate_180`` matches the Phase-1 baseline function. Complexity integers are
a declared order, not a description-length code.
"""

from __future__ import annotations

from collections.abc import Callable

from arc_solver.baseline import identity_grid, rotate_180
from arc_solver.types import Grid, validate_grid


Transform = Callable[[Grid], Grid]

# Lower complexity is simpler. Every ID has a distinct rank; the ID string
# remains the final tie-break if a future table introduces a tie.
GEOMETRY_COMPLEXITY: tuple[tuple[str, int], ...] = (
    ("identity", 0),
    ("reflect_horizontal", 1),
    ("reflect_vertical", 2),
    ("rotate_180", 3),
    ("reflect_main_diagonal", 4),
    ("reflect_anti_diagonal", 5),
    ("rotate_90", 6),
    ("rotate_270", 7),
)


def _checked(grid: Grid) -> Grid:
    if not isinstance(grid, tuple):
        raise TypeError("transform input must already be a validated immutable grid")
    checked = validate_grid(grid)
    if checked != grid:
        raise TypeError("transform input must already be a validated immutable grid")
    return grid


def reflect_horizontal(grid: Grid) -> Grid:
    checked = _checked(grid)
    return tuple(tuple(reversed(row)) for row in checked)


def reflect_vertical(grid: Grid) -> Grid:
    checked = _checked(grid)
    return tuple(tuple(row) for row in reversed(checked))


def rotate_90(grid: Grid) -> Grid:
    checked = _checked(grid)
    height = len(checked)
    width = len(checked[0])
    return tuple(
        tuple(checked[height - 1 - row][column] for row in range(height))
        for column in range(width)
    )


def rotate_270(grid: Grid) -> Grid:
    checked = _checked(grid)
    height = len(checked)
    width = len(checked[0])
    return tuple(
        tuple(checked[row][width - 1 - column] for row in range(height))
        for column in range(width)
    )


def reflect_main_diagonal(grid: Grid) -> Grid:
    checked = _checked(grid)
    height = len(checked)
    width = len(checked[0])
    return tuple(
        tuple(checked[row][column] for row in range(height))
        for column in range(width)
    )


def reflect_anti_diagonal(grid: Grid) -> Grid:
    checked = _checked(grid)
    height = len(checked)
    width = len(checked[0])
    return tuple(
        tuple(checked[height - 1 - row][width - 1 - column] for row in range(height))
        for column in range(width)
    )


TRANSFORMS: dict[str, Transform] = {
    "identity": identity_grid,
    "reflect_horizontal": reflect_horizontal,
    "reflect_vertical": reflect_vertical,
    "rotate_180": rotate_180,
    "reflect_main_diagonal": reflect_main_diagonal,
    "reflect_anti_diagonal": reflect_anti_diagonal,
    "rotate_90": rotate_90,
    "rotate_270": rotate_270,
}


def apply_geometry(geometry_id: str, grid: Grid) -> Grid:
    try:
        function = TRANSFORMS[geometry_id]
    except KeyError as exc:
        raise KeyError(f"unknown geometry: {geometry_id}") from exc
    return function(grid)


def geometry_ids() -> tuple[str, ...]:
    return tuple(name for name, _complexity in GEOMETRY_COMPLEXITY)
