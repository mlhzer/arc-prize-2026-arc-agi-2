"""Frozen one- and two-step compositional grid programs.

The instruction definitions and enumeration order match the audited grammar.
Training demonstration outputs are the only fit targets. Test inputs are
not read here.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

from arc_solver.canon import SCHEMA_VERSION, content_sha256
from arc_solver.transforms import apply_geometry, geometry_ids
from arc_solver.translation import modal_color
from arc_solver.types import MAX_DIM, ArcValidationError, Grid, Task, validate_grid


GENERATOR_VERSION = "phase2.compositional_grid_programs.v6"
RANKING_VERSION = "phase2.rank.compositional_grid_programs.v6"
PROGRAM_DOMAIN = "arc.audit.compositional_program"
HYPOTHESIS_DOMAIN = "arc.phase2.compositional_hypothesis"
PREDICTION_DOMAIN = "arc.audit.compositional_prediction"
PRIMITIVE_ORDER = (
    "d4",
    "foreground_crop",
    "border_trim",
    "mirror_horizontal",
    "mirror_vertical",
    "tile",
    "colour_mask",
    "largest_component_crop",
)
TILE_FACTORS = (2, 3)
NEIGHBORS = ((-1, 0), (1, 0), (0, -1), (0, 1))
Step = tuple[tuple[str, object], ...]


@dataclass(frozen=True, slots=True)
class CompositionHypothesis:
    schema_version: int
    hypothesis_id: str
    program_id: str
    task_id: str
    steps: tuple[Step, ...]
    length: int
    enumeration_index: int
    fit_class: str
    matched_geometry_id: str | None
    generator_version: str


@dataclass(frozen=True, slots=True)
class CompositionResult:
    hypotheses: tuple[CompositionHypothesis, ...]
    programs_generated: int
    programs_executed: int
    search_finished: bool
    successful_executions: int
    unique_predictions: int
    serialization_duplicates: int
    failure_reasons: tuple[tuple[str, int], ...]
    status: str


def components(source: Grid, background: int) -> tuple[tuple[tuple[int, int, int], ...], ...]:
    height = len(source)
    width = len(source[0])
    seen = [[False for _column in range(width)] for _row in range(height)]
    found: list[tuple[tuple[int, int, int], ...]] = []
    for row in range(height):
        for column in range(width):
            if seen[row][column] or source[row][column] == background:
                continue
            stack = [(row, column)]
            seen[row][column] = True
            cells: list[tuple[int, int, int]] = []
            while stack:
                current_row, current_column = stack.pop()
                cells.append((current_row, current_column, source[current_row][current_column]))
                for row_delta, column_delta in NEIGHBORS:
                    next_row = current_row + row_delta
                    next_column = current_column + column_delta
                    if not (0 <= next_row < height and 0 <= next_column < width):
                        continue
                    if seen[next_row][next_column] or source[next_row][next_column] == background:
                        continue
                    seen[next_row][next_column] = True
                    stack.append((next_row, next_column))
            found.append(tuple(sorted(cells)))
    return tuple(found)


def _crop(source: Grid, row_0: int, row_1: int, column_0: int, column_1: int) -> Grid:
    return tuple(tuple(row[column_0:column_1 + 1]) for row in source[row_0:row_1 + 1])


def apply_instruction(instruction: dict[str, object], source: Grid) -> tuple[Grid | None, str | None]:
    primitive = instruction["primitive"]
    if primitive == "d4":
        return apply_geometry(str(instruction["geometry_id"]), source), None
    if primitive == "foreground_crop":
        background = modal_color(source)
        coordinates = [
            (row, column)
            for row, cells in enumerate(source)
            for column, cell in enumerate(cells)
            if cell != background
        ]
        if not coordinates:
            return None, "empty_foreground"
        return _crop(
            source,
            min(row for row, _column in coordinates),
            max(row for row, _column in coordinates),
            min(column for _row, column in coordinates),
            max(column for _row, column in coordinates),
        ), None
    if primitive == "border_trim":
        background = modal_color(source)
        rows = [list(row) for row in source]
        while rows and rows[0]:
            changed = False
            if all(cell == background for cell in rows[0]):
                rows.pop(0)
                changed = True
            if rows and all(cell == background for cell in rows[-1]):
                rows.pop()
                changed = True
            if not rows:
                return None, "empty_grid"
            if all(row[0] == background for row in rows):
                for row in rows:
                    del row[0]
                changed = True
            if not rows or not rows[0]:
                return None, "empty_grid"
            if all(row[-1] == background for row in rows):
                for row in rows:
                    row.pop()
                changed = True
            if not rows[0]:
                return None, "empty_grid"
            if not changed:
                break
        if not rows or not rows[0]:
            return None, "empty_grid"
        return tuple(tuple(row) for row in rows), None
    if primitive == "mirror_horizontal":
        if len(source[0]) * 2 > MAX_DIM:
            return None, "dimension_limit"
        return tuple(row + tuple(reversed(row)) for row in source), None
    if primitive == "mirror_vertical":
        if len(source) * 2 > MAX_DIM:
            return None, "dimension_limit"
        return source + tuple(reversed(source)), None
    if primitive == "tile":
        row_factor = int(instruction["row_factor"])
        column_factor = int(instruction["column_factor"])
        if len(source) * row_factor > MAX_DIM or len(source[0]) * column_factor > MAX_DIM:
            return None, "dimension_limit"
        tiled = tuple(row * column_factor for _repeat in range(row_factor) for row in source)
        return tiled, None
    if primitive == "colour_mask":
        background = modal_color(source)
        colour = int(instruction["colour"])
        return tuple(
            tuple(cell if cell == colour else background for cell in row)
            for row in source
        ), None
    if primitive == "largest_component_crop":
        background = modal_color(source)
        parts = components(source, background)
        if not parts:
            return None, "empty_foreground"
        best = max(len(part) for part in parts)
        selected = [cell for part in parts if len(part) == best for cell in part]
        return _crop(
            source,
            min(row for row, _column, _colour in selected),
            max(row for row, _column, _colour in selected),
            min(column for _row, column, _colour in selected),
            max(column for _row, column, _colour in selected),
        ), None
    raise KeyError(primitive)


def instruction_palette(colours: tuple[int, ...] | list[int]) -> list[dict[str, object]]:
    instructions: list[dict[str, object]] = []
    for geometry_id in geometry_ids():
        instructions.append({"geometry_id": geometry_id, "primitive": "d4"})
    instructions.append({"primitive": "foreground_crop"})
    instructions.append({"primitive": "border_trim"})
    instructions.append({"primitive": "mirror_horizontal"})
    instructions.append({"primitive": "mirror_vertical"})
    for row_factor in TILE_FACTORS:
        for column_factor in TILE_FACTORS:
            instructions.append(
                {"column_factor": column_factor, "primitive": "tile", "row_factor": row_factor}
            )
    for colour in colours:
        instructions.append({"colour": colour, "primitive": "colour_mask"})
    instructions.append({"primitive": "largest_component_crop"})
    return instructions


def programs_for(instructions: list[dict[str, object]]) -> list[list[dict[str, object]]]:
    singles = [[step] for step in instructions]
    pairs = [[first, second] for first in instructions for second in instructions]
    return singles + pairs


def freeze_steps(program: list[dict[str, object]]) -> tuple[Step, ...]:
    return tuple(tuple(sorted(step.items())) for step in program)


def step_dict(step: Step) -> dict[str, object]:
    return dict(step)


def program_payload(steps: tuple[Step, ...]) -> list[dict[str, object]]:
    return [step_dict(step) for step in steps]


def program_id(steps: tuple[Step, ...]) -> str:
    return content_sha256(PROGRAM_DOMAIN, SCHEMA_VERSION, {"steps": program_payload(steps)})


def apply_program(steps: tuple[Step, ...], grid: Grid) -> Grid | None:
    current: Grid | None = grid
    for step in steps:
        if current is None:
            return None
        current, _reason = apply_instruction(step_dict(step), current)
    if current is None:
        return None
    return validate_grid(current)


def classify_fit(inputs: tuple[Grid, ...], predicted: list[Grid]) -> tuple[str, str | None]:
    if all(left == right for left, right in zip(predicted, inputs, strict=True)):
        return "identity", "identity"
    for geometry_id in geometry_ids():
        if all(
            prediction == apply_geometry(geometry_id, source)
            for prediction, source in zip(predicted, inputs, strict=True)
        ):
            return "geometric", geometry_id
    return "nontrivial", None


def d4_compatible_geometries(task: Task) -> list[str]:
    matched = []
    for geometry_id in geometry_ids():
        compatible = True
        for pair in task.train:
            transformed = apply_geometry(geometry_id, pair.input)
            if (len(transformed), len(transformed[0])) != (len(pair.output), len(pair.output[0])):
                compatible = False
                break
        if compatible:
            matched.append(geometry_id)
    return matched


def _hypothesis(
    *,
    task_id: str,
    steps: tuple[Step, ...],
    enumeration_index: int,
    fit_class: str,
    matched_geometry_id: str | None,
) -> CompositionHypothesis:
    identity = program_id(steps)
    draft = {
        "enumeration_index": enumeration_index,
        "fit_class": fit_class,
        "generator_version": GENERATOR_VERSION,
        "matched_geometry_id": matched_geometry_id,
        "program_id": identity,
        "schema_version": SCHEMA_VERSION,
        "steps": program_payload(steps),
        "task_id": task_id,
    }
    return CompositionHypothesis(
        schema_version=SCHEMA_VERSION,
        hypothesis_id=content_sha256(HYPOTHESIS_DOMAIN, SCHEMA_VERSION, draft),
        program_id=identity,
        task_id=task_id,
        steps=steps,
        length=len(steps),
        enumeration_index=enumeration_index,
        fit_class=fit_class,
        matched_geometry_id=matched_geometry_id,
        generator_version=GENERATOR_VERSION,
    )


def rank_composition_hypotheses(
    hypotheses: tuple[CompositionHypothesis, ...],
) -> tuple[CompositionHypothesis, ...]:
    return tuple(sorted(hypotheses, key=lambda item: (item.enumeration_index, item.program_id)))


def infer_composition(task: Task, *, budget: int = 756) -> CompositionResult:
    """Infer from training demonstrations only. The test field is not read."""

    if not isinstance(task, Task):
        raise ArcValidationError("composition inference accepts a challenge Task only")
    colours = tuple(sorted({cell for pair in task.train for row in pair.input for cell in row}))
    instructions = instruction_palette(colours)
    programs = programs_for(instructions)
    generated = len(programs)
    limit = min(generated, budget)
    inputs = tuple(pair.input for pair in task.train)
    targets = tuple(pair.output for pair in task.train)
    cache: list[list[tuple[Grid | None, str | None]]] = []
    for source in inputs:
        cache.append([apply_instruction(instruction, source) for instruction in instructions])
    instruction_index = {id(instruction): index for index, instruction in enumerate(instructions)}
    failures: Counter[str] = Counter()
    predictions: set[str] = set()
    seen_programs: set[str] = set()
    duplicates = 0
    successful = 0
    found: list[CompositionHypothesis] = []
    for enumeration_index, program in enumerate(programs[:limit]):
        failure = None
        predicted: list[Grid] = []
        for demo_index, _source in enumerate(inputs):
            current, reason = cache[demo_index][instruction_index[id(program[0])]]
            if current is None:
                failure = f"{program[0]['primitive']}:{reason}"
                break
            for step in program[1:]:
                current, reason = apply_instruction(step, current)
                if current is None:
                    failure = f"{step['primitive']}:{reason}"
                    break
            if failure is not None:
                break
            if current is None:
                failure = "undefined"
                break
            predicted.append(current)
        if failure is not None:
            failures[failure] += 1
            continue
        successful += 1
        predictions.add(
            content_sha256(PREDICTION_DOMAIN, SCHEMA_VERSION, [[[cell for cell in row] for row in item] for item in predicted])
        )
        if not all(left == right for left, right in zip(predicted, targets, strict=True)):
            continue
        steps = freeze_steps(program)
        identity = program_id(steps)
        if identity in seen_programs:
            duplicates += 1
            continue
        seen_programs.add(identity)
        fit_class, geometry_id = classify_fit(inputs, predicted)
        found.append(
            _hypothesis(
                task_id=task.task_id,
                steps=steps,
                enumeration_index=enumeration_index,
                fit_class=fit_class,
                matched_geometry_id=geometry_id,
            )
        )
    finished = generated <= budget
    ranked = rank_composition_hypotheses(tuple(found))
    nontrivial = any(item.fit_class == "nontrivial" for item in ranked)
    if not finished:
        status = "budget_limited"
    elif nontrivial:
        status = "nontrivial_fit"
    elif ranked:
        status = "geometric_or_identity_fit"
    else:
        status = "complete_no_fit"
    return CompositionResult(
        hypotheses=ranked,
        programs_generated=generated,
        programs_executed=limit,
        search_finished=finished,
        successful_executions=successful,
        unique_predictions=len(predictions),
        serialization_duplicates=duplicates,
        failure_reasons=tuple(sorted(failures.items())),
        status=status,
    )


def select_composition_attempts(
    grid: Grid,
    ranked: tuple[CompositionHypothesis, ...],
) -> tuple[Grid, Grid, tuple[str, str], int, str]:
    from arc_solver.baseline import identity_grid, rotate_180

    distinct: list[tuple[Grid, str]] = []
    for hypothesis in ranked:
        produced = apply_program(hypothesis.steps, grid)
        if produced is None:
            continue
        if all(produced != previous for previous, _source in distinct):
            distinct.append((produced, hypothesis.hypothesis_id))
        if len(distinct) == 2:
            break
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
