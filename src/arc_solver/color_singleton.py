"""Colour-specific shifts restricted to singleton foreground colours.

This is Phase 2 v4. A source colour may be searched only when every
demonstration in which it is not the modal background contains exactly one
cell of that colour. Other foreground colours stay at ``(0, 0)``. The node
budget and offset domain match Phase 2 v3.
"""

from __future__ import annotations

from dataclasses import dataclass

from arc_solver.canon import SCHEMA_VERSION, content_sha256
from arc_solver.hypothesis import apply_color_map
from arc_solver.transforms import GEOMETRY_COMPLEXITY, apply_geometry, geometry_ids
from arc_solver.translation import modal_color
from arc_solver.types import ArcValidationError, Grid, Task, validate_grid


GENERATOR_VERSION = "phase2.color_singleton_shift_search.v4"
RANKING_VERSION = "phase2.rank.color_singleton_shift.v4"
UNSEEN_COLOR_POLICY = "identity"
HYPOTHESIS_DOMAIN = "arc.phase2.color_singleton_hypothesis"
DEFAULT_MAX_NODES = 10_000


@dataclass(frozen=True, slots=True)
class SingletonShiftHypothesis:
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
class SingletonShiftResult:
    hypotheses: tuple[SingletonShiftHypothesis, ...]
    nodes: int
    budget_exhausted: bool
    eligible_colour_count: int
    search_status: str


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


def eligible_colour_count(task: Task) -> int:
    """Count singleton foreground colours. Colour counts are unchanged by D4."""

    eligible: set[int] = set()
    blocked: set[int] = set()
    for pair in task.train:
        background = modal_color(pair.input)
        for color, cells in _positions(pair.input, background).items():
            if len(cells) == 1:
                eligible.add(color)
            else:
                blocked.add(color)
    return len(eligible - blocked)


def apply_singleton_shift(hypothesis: SingletonShiftHypothesis, grid: Grid) -> Grid | None:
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


def _payload(hypothesis: SingletonShiftHypothesis) -> dict[str, object]:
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
) -> SingletonShiftHypothesis:
    non_identity = sum(1 for source, destination in color_map if source != destination)
    translation_complexity = sum(abs(dy) + abs(dx) for _color, dy, dx in shifts)
    draft = SingletonShiftHypothesis(
        schema_version=SCHEMA_VERSION,
        hypothesis_id="",
        task_id=task_id,
        geometry_id=geometry_id,
        geometry_complexity=geometry_complexity,
        shifts=shifts,
        translation_complexity=translation_complexity,
        color_map=color_map,
        unseen_color_policy=UNSEEN_COLOR_POLICY,
        non_identity_assignment_count=non_identity,
        demonstration_fit="exact",
        generator_version=GENERATOR_VERSION,
    )
    hypothesis_id = content_sha256(HYPOTHESIS_DOMAIN, SCHEMA_VERSION, _payload(draft))
    return SingletonShiftHypothesis(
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


def _partition(demos: tuple[_Demo, ...]) -> tuple[list[int], list[int]]:
    colours = sorted({color for demo in demos for color in demo.positions})
    eligible: list[int] = []
    ineligible: list[int] = []
    for color in colours:
        counts = [len(demo.positions[color]) for demo in demos if color in demo.positions]
        if counts and all(count == 1 for count in counts):
            eligible.append(color)
        else:
            ineligible.append(color)
    return eligible, ineligible


def search_singleton_shifts(task: Task, *, max_nodes: int = DEFAULT_MAX_NODES) -> SingletonShiftResult:
    """Infer from training demonstrations only. Test inputs are not read."""

    if not isinstance(task, Task):
        raise ArcValidationError("singleton-shift inference accepts a challenge Task only")
    if type(max_nodes) is not int or max_nodes < 0:
        raise ArcValidationError("singleton-shift node budget must be a non-negative integer")
    complexity = dict(GEOMETRY_COMPLEXITY)
    found: dict[str, SingletonShiftHypothesis] = {}
    nodes = 0
    exhausted = False
    eligible_count = eligible_colour_count(task)

    def record(geometry_id: str, shifts: dict[int, tuple[int, int]], mapping: dict[int, int]) -> None:
        hypothesis = _make(
            task_id=task.task_id,
            geometry_id=geometry_id,
            geometry_complexity=complexity[geometry_id],
            shifts=tuple((color, dy, dx) for color, (dy, dx) in sorted(shifts.items())),
            color_map=tuple(sorted(mapping.items())),
        )
        if any(apply_singleton_shift(hypothesis, pair.input) != pair.output for pair in task.train):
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
        eligible, ineligible = _partition(demos)
        offsets: dict[int, tuple[tuple[int, int], ...]] = {}
        impossible = False
        for color in eligible:
            legal = _legal_offsets(demos, color)
            if not legal:
                impossible = True
                break
            offsets[color] = legal
        if impossible:
            continue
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
                    if not (0 <= next_row < demo.height and 0 <= next_column < demo.width):
                        return False
                    if (next_row, next_column) in occupied[index]:
                        return False
                    destination = demo.output[next_row][next_column]
                    if required is None:
                        required = destination
                    elif required != destination:
                        return False
                    landed.append((next_row, next_column))
                staged.append((index, tuple(landed)))
            if required is None:
                return False
            mapping[color] = required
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

        fixed_ok = True
        for color in ineligible:
            if not place(color, 0, 0):
                fixed_ok = False
                break
        if not fixed_ok:
            continue
        if not eligible:
            final = _background_map(demos, occupied, mapping)
            if final is not None:
                record(geometry_id, dict(assigned), final)
            continue
        ordered = sorted(eligible, key=lambda color: (len(offsets[color]), color))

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

    if exhausted and found:
        status = "budget_exhausted_with_hypothesis"
    elif exhausted:
        status = "budget_exhausted_without_hypothesis"
    elif found:
        status = "complete_fit"
    else:
        status = "complete_no_fit"
    ranked = rank_singleton_hypotheses(tuple(found.values()))
    return SingletonShiftResult(
        hypotheses=ranked,
        nodes=nodes,
        budget_exhausted=exhausted,
        eligible_colour_count=eligible_count,
        search_status=status,
    )


def rank_singleton_hypotheses(
    hypotheses: tuple[SingletonShiftHypothesis, ...],
) -> tuple[SingletonShiftHypothesis, ...]:
    return tuple(
        sorted(
            hypotheses,
            key=lambda item: (
                item.non_identity_assignment_count,
                item.geometry_complexity,
                item.geometry_id,
                item.translation_complexity,
                tuple((color, abs(dy) + abs(dx), dy, dx) for color, dy, dx in item.shifts),
            ),
        )
    )


def select_singleton_attempts(
    grid: Grid,
    ranked: tuple[SingletonShiftHypothesis, ...],
) -> tuple[Grid, Grid, tuple[str, str], int, str]:
    from arc_solver.baseline import identity_grid, rotate_180

    distinct: list[tuple[Grid, str]] = []
    for hypothesis in ranked:
        produced = apply_singleton_shift(hypothesis, grid)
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
