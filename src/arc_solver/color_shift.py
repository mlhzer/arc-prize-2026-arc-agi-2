"""Colour-specific shifts after one shared D4 geometry.

Each non-background colour moves by one shared ``(dy, dx)``. The modal
background of a demonstration is stationary fill. A search node is one
attempted assignment of an offset to one colour. The task budget is fixed
before any test score is known.
"""

from __future__ import annotations

from dataclasses import dataclass

from arc_solver.canon import SCHEMA_VERSION, content_sha256
from arc_solver.hypothesis import apply_color_map
from arc_solver.transforms import GEOMETRY_COMPLEXITY, apply_geometry, geometry_ids
from arc_solver.translation import modal_color
from arc_solver.types import ArcValidationError, Grid, Task, validate_grid


GENERATOR_VERSION = "phase2.color_specific_shift_search.v3"
RANKING_VERSION = "phase2.rank.color_specific_shift.v3"
UNSEEN_COLOR_POLICY = "identity"
HYPOTHESIS_DOMAIN = "arc.phase2.color_shift_hypothesis"
DEFAULT_MAX_NODES = 10_000


@dataclass(frozen=True, slots=True)
class ColorShiftHypothesis:
    schema_version: int
    hypothesis_id: str
    task_id: str
    geometry_id: str
    geometry_complexity: int
    shifts: tuple[tuple[int, int, int], ...]
    translation_complexity: int
    color_map: tuple[tuple[int, int], ...]
    unseen_color_policy: str
    non_identity_assignment_count: int
    demonstration_fit: str
    generator_version: str


@dataclass(frozen=True, slots=True)
class ColorShiftResult:
    hypotheses: tuple[ColorShiftHypothesis, ...]
    nodes: int
    budget_exhausted: bool


@dataclass(frozen=True, slots=True)
class _Demo:
    background: int
    positions: dict[int, tuple[tuple[int, int], ...]]
    output: Grid
    height: int
    width: int


def _shape(grid: Grid) -> tuple[int, int]:
    return len(grid), len(grid[0])


def _positions(grid: Grid, background: int) -> dict[int, tuple[tuple[int, int], ...]]:
    found: dict[int, list[tuple[int, int]]] = {}
    for row_index, row in enumerate(grid):
        for column_index, cell in enumerate(row):
            if cell == background:
                continue
            found.setdefault(cell, []).append((row_index, column_index))
    return {color: tuple(cells) for color, cells in found.items()}


def _offset_interval(cells: tuple[tuple[int, int], ...], height: int, width: int) -> tuple[int, int, int, int]:
    rows = [row for row, _column in cells]
    columns = [column for _row, column in cells]
    return (
        -min(rows),
        height - 1 - max(rows),
        -min(columns),
        width - 1 - max(columns),
    )


def _legal_offsets(demos: tuple[_Demo, ...], color: int) -> tuple[tuple[int, int], ...]:
    dy_min, dy_max = -10**9, 10**9
    dx_min, dx_max = -10**9, 10**9
    seen = False
    for demo in demos:
        cells = demo.positions.get(color)
        if not cells:
            continue
        seen = True
        interval = _offset_interval(cells, demo.height, demo.width)
        dy_min = max(dy_min, interval[0])
        dy_max = min(dy_max, interval[1])
        dx_min = max(dx_min, interval[2])
        dx_max = min(dx_max, interval[3])
    if not seen or dy_min > dy_max or dx_min > dx_max:
        return ()
    offsets = (
        (dy, dx)
        for dy in range(dy_min, dy_max + 1)
        for dx in range(dx_min, dx_max + 1)
    )
    return tuple(sorted(offsets, key=lambda item: (abs(item[0]) + abs(item[1]), item[0], item[1])))


def _ordered_offsets_key(offset: tuple[int, int]) -> tuple[int, int, int]:
    dy, dx = offset
    return (abs(dy) + abs(dx), dy, dx)


def apply_color_shift(hypothesis: ColorShiftHypothesis, grid: Grid) -> Grid | None:
    transformed = apply_geometry(hypothesis.geometry_id, grid)
    height, width = _shape(transformed)
    background = modal_color(transformed)
    canvas = [[background for _column in range(width)] for _row in range(height)]
    occupied: set[tuple[int, int]] = set()
    shifts = {color: (dy, dx) for color, dy, dx in hypothesis.shifts}
    for row_index, row in enumerate(transformed):
        for column_index, cell in enumerate(row):
            if cell == background:
                continue
            dy, dx = shifts.get(cell, (0, 0))
            next_row = row_index + dy
            next_column = column_index + dx
            if not (0 <= next_row < height and 0 <= next_column < width):
                return None
            if (next_row, next_column) in occupied:
                return None
            occupied.add((next_row, next_column))
            canvas[next_row][next_column] = cell
    painted = validate_grid(tuple(tuple(row) for row in canvas))
    return apply_color_map(
        painted,
        hypothesis.color_map,
        unseen_color_policy=hypothesis.unseen_color_policy,
    )


def _payload(hypothesis: ColorShiftHypothesis) -> dict[str, object]:
    return {
        "color_map": [list(pair) for pair in hypothesis.color_map],
        "demonstration_fit": hypothesis.demonstration_fit,
        "generator_version": hypothesis.generator_version,
        "geometry_complexity": hypothesis.geometry_complexity,
        "geometry_id": hypothesis.geometry_id,
        "non_identity_assignment_count": hypothesis.non_identity_assignment_count,
        "schema_version": hypothesis.schema_version,
        "shifts": [list(item) for item in hypothesis.shifts],
        "task_id": hypothesis.task_id,
        "translation_complexity": hypothesis.translation_complexity,
        "unseen_color_policy": hypothesis.unseen_color_policy,
    }


def _make(
    *,
    task_id: str,
    geometry_id: str,
    geometry_complexity: int,
    shifts: tuple[tuple[int, int, int], ...],
    color_map: tuple[tuple[int, int], ...],
) -> ColorShiftHypothesis:
    non_identity = sum(1 for source, destination in color_map if source != destination)
    complexity = sum(abs(dy) + abs(dx) for _color, dy, dx in shifts)
    draft = ColorShiftHypothesis(
        schema_version=SCHEMA_VERSION,
        hypothesis_id="",
        task_id=task_id,
        geometry_id=geometry_id,
        geometry_complexity=geometry_complexity,
        shifts=shifts,
        translation_complexity=complexity,
        color_map=color_map,
        unseen_color_policy=UNSEEN_COLOR_POLICY,
        non_identity_assignment_count=non_identity,
        demonstration_fit="exact",
        generator_version=GENERATOR_VERSION,
    )
    hypothesis_id = content_sha256(HYPOTHESIS_DOMAIN, SCHEMA_VERSION, _payload(draft))
    return ColorShiftHypothesis(
        schema_version=draft.schema_version,
        hypothesis_id=hypothesis_id,
        task_id=draft.task_id,
        geometry_id=draft.geometry_id,
        geometry_complexity=draft.geometry_complexity,
        shifts=draft.shifts,
        translation_complexity=draft.translation_complexity,
        color_map=draft.color_map,
        unseen_color_policy=draft.unseen_color_policy,
        non_identity_assignment_count=draft.non_identity_assignment_count,
        demonstration_fit=draft.demonstration_fit,
        generator_version=draft.generator_version,
    )


def _background_map(
    demos: tuple[_Demo, ...],
    occupied: list[set[tuple[int, int]]],
    mapping: dict[int, int],
) -> dict[int, int] | None:
    final = dict(mapping)
    for demo, covered in zip(demos, occupied, strict=True):
        for row_index, output_row in enumerate(demo.output):
            for column_index, destination in enumerate(output_row):
                if (row_index, column_index) in covered:
                    continue
                previous = final.get(demo.background)
                if previous is not None and previous != destination:
                    return None
                final[demo.background] = destination
    return final


def search_color_shifts(task: Task, *, max_nodes: int = DEFAULT_MAX_NODES) -> ColorShiftResult:
    """Infer from training demonstrations only. Test inputs are not read."""

    if not isinstance(task, Task):
        raise ArcValidationError("colour-shift inference accepts a challenge Task only")
    if type(max_nodes) is not int or max_nodes < 0:
        raise ArcValidationError("colour-shift node budget must be a non-negative integer")
    complexity = dict(GEOMETRY_COMPLEXITY)
    found: dict[str, ColorShiftHypothesis] = {}
    nodes = 0
    exhausted = False

    def record(geometry_id: str, shifts: dict[int, tuple[int, int]], mapping: dict[int, int]) -> None:
        hypothesis = _make(
            task_id=task.task_id,
            geometry_id=geometry_id,
            geometry_complexity=complexity[geometry_id],
            shifts=tuple((color, dy, dx) for color, (dy, dx) in sorted(shifts.items())),
            color_map=tuple(sorted(mapping.items())),
        )
        if any(
            apply_color_shift(hypothesis, pair.input) != pair.output for pair in task.train
        ):
            return
        found[hypothesis.hypothesis_id] = hypothesis

    for geometry_id in geometry_ids():
        if exhausted:
            break
        transformed = tuple(apply_geometry(geometry_id, pair.input) for pair in task.train)
        outputs = tuple(pair.output for pair in task.train)
        if any(_shape(left) != _shape(right) for left, right in zip(transformed, outputs, strict=True)):
            continue
        demos = tuple(
            _Demo(
                background=modal_color(grid),
                positions=_positions(grid, modal_color(grid)),
                output=output,
                height=_shape(grid)[0],
                width=_shape(grid)[1],
            )
            for grid, output in zip(transformed, outputs, strict=True)
        )
        colours = sorted({color for demo in demos for color in demo.positions})
        offsets = {}
        impossible = False
        for color in colours:
            legal = _legal_offsets(demos, color)
            if not legal:
                impossible = True
                break
            offsets[color] = legal
        if impossible:
            continue
        if not colours:
            mapping = _background_map(demos, [set() for _demo in demos], {})
            if mapping is not None:
                record(geometry_id, {}, mapping)
            continue
        ordered = sorted(colours, key=lambda color: (len(offsets[color]), color))
        occupied = [set() for _demo in demos]
        mapping: dict[int, int] = {}
        assigned: dict[int, tuple[int, int]] = {}

        def place(color: int, dy: int, dx: int) -> bool:
            required = mapping.get(color)
            staged: list[tuple[int, tuple[tuple[int, int], ...]]] = []
            for index, demo in enumerate(demos):
                cells = demo.positions.get(color)
                if not cells:
                    continue
                landed = []
                for row_index, column_index in cells:
                    next_row = row_index + dy
                    next_column = column_index + dx
                    if (next_row, next_column) in occupied[index]:
                        return False
                    destination = demo.output[next_row][next_column]
                    if required is None:
                        required = destination
                    elif required != destination:
                        return False
                    landed.append((next_row, next_column))
                staged.append((index, tuple(landed)))
            mapping[color] = required if required is not None else mapping.get(color, color)
            for index, landed in staged:
                occupied[index].update(landed)
            assigned[color] = (dy, dx)
            return True

        def undo(color: int) -> None:
            dy, dx = assigned.pop(color)
            for index, demo in enumerate(demos):
                cells = demo.positions.get(color)
                if not cells:
                    continue
                for row_index, column_index in cells:
                    occupied[index].discard((row_index + dy, column_index + dx))
            mapping.pop(color, None)

        def walk(index: int) -> None:
            nonlocal nodes, exhausted
            if exhausted:
                return
            if index == len(ordered):
                final = _background_map(demos, occupied, mapping)
                if final is not None:
                    record(geometry_id, dict(assigned), final)
                return
            color = ordered[index]
            for dy, dx in offsets[color]:
                if nodes >= max_nodes:
                    exhausted = True
                    return
                nodes += 1
                if place(color, dy, dx):
                    walk(index + 1)
                    undo(color)
                if exhausted:
                    return

        walk(0)

    ranked = rank_color_shift_hypotheses(tuple(found.values()))
    return ColorShiftResult(hypotheses=ranked, nodes=nodes, budget_exhausted=exhausted)


def rank_color_shift_hypotheses(
    hypotheses: tuple[ColorShiftHypothesis, ...],
) -> tuple[ColorShiftHypothesis, ...]:
    """Fewer recolors, then geometry, then total shift, then the shift vector."""

    return tuple(
        sorted(
            hypotheses,
            key=lambda item: (
                item.non_identity_assignment_count,
                item.geometry_complexity,
                item.geometry_id,
                item.translation_complexity,
                tuple(
                    (color, abs(dy) + abs(dx), dy, dx) for color, dy, dx in item.shifts
                ),
            ),
        )
    )


def select_color_shift_attempts(
    grid: Grid,
    ranked: tuple[ColorShiftHypothesis, ...],
) -> tuple[Grid, Grid, tuple[str, str], int, str]:
    """Same two-attempt rule as Phase 2 v1."""

    from arc_solver.baseline import identity_grid, rotate_180

    distinct: list[tuple[Grid, str]] = []
    for hypothesis in ranked:
        produced = apply_color_shift(hypothesis, grid)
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
        if identity != distinct[0][0]:
            return (
                distinct[0][0],
                identity,
                (distinct[0][1], "phase1:identity"),
                1,
                "one_hypothesis_plus_fallback",
            )
        return (
            distinct[0][0],
            rotated,
            (distinct[0][1], "phase1:rotate_180"),
            1,
            "one_hypothesis_plus_fallback",
        )
    return identity, rotated, ("phase1:identity", "phase1:rotate_180"), 0, "baseline_fallback"
