"""Bounded translation on top of exact-fit geometry and one global color map.

Geometry is applied first. The geometry result must have the same dimensions
as that demonstration's output. One shared ``(dy, dx)`` then shifts every
demonstration on that fixed canvas, without wraparound. Newly uncovered cells
take the modal color of the geometry-transformed input; ties use the lowest
color ID. A shift that would move a non-background cell off the canvas is
rejected. Color mapping is inferred only after the translation, from training
pairs. Unseen colors stay identity.

Version 1 hypotheses are not produced here. ``(0, 0)`` is the zero shift
inside this version.
"""

from __future__ import annotations

from dataclasses import dataclass

from arc_solver.canon import SCHEMA_VERSION, content_sha256
from arc_solver.hypothesis import apply_color_map, infer_color_map
from arc_solver.transforms import GEOMETRY_COMPLEXITY, apply_geometry, geometry_ids
from arc_solver.types import ArcValidationError, Grid, Task, validate_grid


GENERATOR_VERSION = "phase2.bounded_translation_search.v2"
RANKING_VERSION = "phase2.rank.complexity_tuple_translation.v2"
UNSEEN_COLOR_POLICY = "identity"
HYPOTHESIS_DOMAIN = "arc.phase2.translation_hypothesis"


@dataclass(frozen=True, slots=True)
class TranslationHypothesis:
    schema_version: int
    hypothesis_id: str
    task_id: str
    geometry_id: str
    geometry_complexity: int
    dy: int
    dx: int
    translation_complexity: int
    color_map: tuple[tuple[int, int], ...]
    unseen_color_policy: str
    non_identity_assignment_count: int
    demonstration_fit: str
    generator_version: str


def _shape(grid: Grid) -> tuple[int, int]:
    return len(grid), len(grid[0])


def modal_color(grid: Grid) -> int:
    counts: dict[int, int] = {}
    for row in grid:
        for cell in row:
            counts[cell] = counts.get(cell, 0) + 1
    best = max(counts.values())
    return min(color for color, count in counts.items() if count == best)


def _foreground_bounds(grid: Grid, background: int) -> tuple[int, int, int, int] | None:
    rows: list[int] = []
    columns: list[int] = []
    for row_index, row in enumerate(grid):
        for column_index, cell in enumerate(row):
            if cell != background:
                rows.append(row_index)
                columns.append(column_index)
    if not rows:
        return None
    return min(rows), max(rows), min(columns), max(columns)


def _legal_interval(grid: Grid) -> tuple[int, int, int, int] | None:
    """Inclusive ``(dy_min, dy_max, dx_min, dx_max)`` on this grid's own canvas.

    ``None`` means every cell is background, so every shift paints the same
    canvas and the caller may use a single representative.
    """

    height, width = _shape(grid)
    background = modal_color(grid)
    bounds = _foreground_bounds(grid, background)
    if bounds is None:
        return None
    row_0, row_1, column_0, column_1 = bounds
    return (-row_0, height - 1 - row_1, -column_0, width - 1 - column_1)


def translate(grid: Grid, dy: int, dx: int) -> Grid | None:
    """Shift ``grid`` on a canvas of the same size. ``None`` means foreground clipping."""

    height, width = _shape(grid)
    background = modal_color(grid)
    canvas = [[background for _column in range(width)] for _row in range(height)]
    for row_index, row in enumerate(grid):
        for column_index, cell in enumerate(row):
            next_row = row_index + dy
            next_column = column_index + dx
            inside = 0 <= next_row < height and 0 <= next_column < width
            if inside:
                canvas[next_row][next_column] = cell
            elif cell != background:
                return None
    return validate_grid(tuple(tuple(row) for row in canvas))


def _shared_shifts(transformed: tuple[Grid, ...]) -> tuple[tuple[int, int], ...]:
    dy_min, dy_max = -10**9, 10**9
    dx_min, dx_max = -10**9, 10**9
    constrained = False
    for grid in transformed:
        interval = _legal_interval(grid)
        if interval is None:
            continue
        constrained = True
        dy_min = max(dy_min, interval[0])
        dy_max = min(dy_max, interval[1])
        dx_min = max(dx_min, interval[2])
        dx_max = min(dx_max, interval[3])
    if not constrained:
        return ((0, 0),)
    if dy_min > dy_max or dx_min > dx_max:
        return ()
    return tuple(
        (dy, dx)
        for dy in range(dy_min, dy_max + 1)
        for dx in range(dx_min, dx_max + 1)
    )


def apply_translation_hypothesis(hypothesis: TranslationHypothesis, grid: Grid) -> Grid | None:
    transformed = apply_geometry(hypothesis.geometry_id, grid)
    shifted = translate(transformed, hypothesis.dy, hypothesis.dx)
    if shifted is None:
        return None
    return apply_color_map(
        shifted,
        hypothesis.color_map,
        unseen_color_policy=hypothesis.unseen_color_policy,
    )


def _payload(hypothesis: TranslationHypothesis) -> dict[str, object]:
    return {
        "color_map": [list(pair) for pair in hypothesis.color_map],
        "demonstration_fit": hypothesis.demonstration_fit,
        "dx": hypothesis.dx,
        "dy": hypothesis.dy,
        "generator_version": hypothesis.generator_version,
        "geometry_complexity": hypothesis.geometry_complexity,
        "geometry_id": hypothesis.geometry_id,
        "non_identity_assignment_count": hypothesis.non_identity_assignment_count,
        "schema_version": hypothesis.schema_version,
        "task_id": hypothesis.task_id,
        "translation_complexity": hypothesis.translation_complexity,
        "unseen_color_policy": hypothesis.unseen_color_policy,
    }


def _make(
    *,
    task_id: str,
    geometry_id: str,
    geometry_complexity: int,
    dy: int,
    dx: int,
    color_map: tuple[tuple[int, int], ...],
) -> TranslationHypothesis:
    non_identity = sum(1 for source, destination in color_map if source != destination)
    draft = TranslationHypothesis(
        schema_version=SCHEMA_VERSION,
        hypothesis_id="",
        task_id=task_id,
        geometry_id=geometry_id,
        geometry_complexity=geometry_complexity,
        dy=dy,
        dx=dx,
        translation_complexity=abs(dy) + abs(dx),
        color_map=color_map,
        unseen_color_policy=UNSEEN_COLOR_POLICY,
        non_identity_assignment_count=non_identity,
        demonstration_fit="exact",
        generator_version=GENERATOR_VERSION,
    )
    hypothesis_id = content_sha256(HYPOTHESIS_DOMAIN, SCHEMA_VERSION, _payload(draft))
    return TranslationHypothesis(
        schema_version=draft.schema_version,
        hypothesis_id=hypothesis_id,
        task_id=draft.task_id,
        geometry_id=draft.geometry_id,
        geometry_complexity=draft.geometry_complexity,
        dy=draft.dy,
        dx=draft.dx,
        translation_complexity=draft.translation_complexity,
        color_map=draft.color_map,
        unseen_color_policy=draft.unseen_color_policy,
        non_identity_assignment_count=draft.non_identity_assignment_count,
        demonstration_fit=draft.demonstration_fit,
        generator_version=draft.generator_version,
    )


def infer_translation_hypotheses(task: Task) -> tuple[TranslationHypothesis, ...]:
    """Infer from training demonstrations only. The test field is not read."""

    if not isinstance(task, Task):
        raise ArcValidationError("translation inference accepts a challenge Task only")
    complexity = dict(GEOMETRY_COMPLEXITY)
    retained: list[TranslationHypothesis] = []
    outputs = tuple(pair.output for pair in task.train)
    for geometry_id in geometry_ids():
        transformed = tuple(apply_geometry(geometry_id, pair.input) for pair in task.train)
        if any(_shape(left) != _shape(right) for left, right in zip(transformed, outputs, strict=True)):
            continue
        for dy, dx in _shared_shifts(transformed):
            shifted_rows = []
            rejected = False
            for grid in transformed:
                shifted = translate(grid, dy, dx)
                if shifted is None:
                    rejected = True
                    break
                shifted_rows.append(shifted)
            if rejected:
                continue
            shifted_inputs = tuple(shifted_rows)
            color_map = infer_color_map(shifted_inputs, outputs)
            if color_map is None:
                continue
            hypothesis = _make(
                task_id=task.task_id,
                geometry_id=geometry_id,
                geometry_complexity=complexity[geometry_id],
                dy=dy,
                dx=dx,
                color_map=color_map,
            )
            if any(
                apply_translation_hypothesis(hypothesis, pair.input) != pair.output
                for pair in task.train
            ):
                continue
            retained.append(hypothesis)
    return tuple(retained)


def rank_translation_hypotheses(
    hypotheses: tuple[TranslationHypothesis, ...],
) -> tuple[TranslationHypothesis, ...]:
    """v1 key, then Manhattan shift, then dy, then dx."""

    return tuple(
        sorted(
            hypotheses,
            key=lambda item: (
                item.non_identity_assignment_count,
                item.geometry_complexity,
                item.geometry_id,
                item.translation_complexity,
                item.dy,
                item.dx,
            ),
        )
    )


def select_translation_attempts(
    grid: Grid,
    ranked: tuple[TranslationHypothesis, ...],
) -> tuple[Grid, Grid, tuple[str, str], int, str]:
    """Same two-attempt rule as Phase 2 v1, applied to translation hypotheses."""

    from arc_solver.baseline import identity_grid, rotate_180

    distinct: list[tuple[Grid, str]] = []
    for hypothesis in ranked:
        produced = apply_translation_hypothesis(hypothesis, grid)
        if produced is None:
            continue
        produced = validate_grid(produced)
        if all(produced != previous for previous, _source in distinct):
            distinct.append((produced, hypothesis.hypothesis_id))
    identity = identity_grid(grid)
    rotated = rotate_180(grid)
    if len(distinct) >= 2:
        return (
            distinct[0][0],
            distinct[1][0],
            (distinct[0][1], distinct[1][1]),
            len(distinct),
            "two_hypotheses",
        )
    if len(distinct) == 1:
        attempt_1 = distinct[0][0]
        if identity != attempt_1:
            return (
                attempt_1,
                identity,
                (distinct[0][1], "phase1:identity"),
                1,
                "one_hypothesis_plus_fallback",
            )
        return (
            attempt_1,
            rotated,
            (distinct[0][1], "phase1:rotate_180"),
            1,
            "one_hypothesis_plus_fallback",
        )
    return identity, rotated, ("phase1:identity", "phase1:rotate_180"), 0, "baseline_fallback"
