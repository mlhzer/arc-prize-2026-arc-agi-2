"""Exact-fit geometry plus one global color map.

A hypothesis is retained only when one geometry and one color function
reproduce every training output. Color 0 is an ordinary color. An input color
may map to the same output color as another input color. A repeated input
color that would require two output colors rejects the hypothesis.

Unseen colors use the identity default: ``c -> c``.
"""

from __future__ import annotations

from dataclasses import dataclass

from arc_solver.canon import SCHEMA_VERSION, content_sha256
from arc_solver.transforms import GEOMETRY_COMPLEXITY, apply_geometry, geometry_ids
from arc_solver.types import ArcValidationError, Grid, Task, validate_grid


GENERATOR_VERSION = "phase2.exact_fit_transform_search.v1"
RANKING_VERSION = "phase2.rank.complexity_tuple.v1"
UNSEEN_COLOR_POLICY = "identity"
HYPOTHESIS_DOMAIN = "arc.phase2.hypothesis"


@dataclass(frozen=True, slots=True)
class TransformHypothesis:
    schema_version: int
    hypothesis_id: str
    task_id: str
    geometry_id: str
    geometry_complexity: int
    color_map: tuple[tuple[int, int], ...]
    unseen_color_policy: str
    non_identity_assignment_count: int
    demonstration_fit: str
    generator_version: str


def _shape(grid: Grid) -> tuple[int, int]:
    return len(grid), len(grid[0])


def infer_color_map(
    transformed_inputs: tuple[Grid, ...],
    outputs: tuple[Grid, ...],
) -> tuple[tuple[int, int], ...] | None:
    if len(transformed_inputs) != len(outputs):
        raise ArcValidationError("color-map inference received mismatched pairs")
    mapping: dict[int, int] = {}
    for transformed, output in zip(transformed_inputs, outputs, strict=True):
        if _shape(transformed) != _shape(output):
            return None
        for row_index, row in enumerate(transformed):
            for column_index, source in enumerate(row):
                destination = output[row_index][column_index]
                previous = mapping.get(source)
                if previous is not None and previous != destination:
                    return None
                mapping[source] = destination
    return tuple(sorted(mapping.items()))


def apply_color_map(
    grid: Grid,
    color_map: tuple[tuple[int, int], ...],
    *,
    unseen_color_policy: str = UNSEEN_COLOR_POLICY,
) -> Grid:
    if unseen_color_policy != UNSEEN_COLOR_POLICY:
        raise ArcValidationError(f"unsupported unseen-color policy: {unseen_color_policy}")
    mapping = dict(color_map)
    recolored = tuple(
        tuple(mapping[cell] if cell in mapping else cell for cell in row)
        for row in grid
    )
    return validate_grid(recolored)


def apply_hypothesis(hypothesis: TransformHypothesis, grid: Grid) -> Grid:
    transformed = apply_geometry(hypothesis.geometry_id, grid)
    return apply_color_map(
        transformed,
        hypothesis.color_map,
        unseen_color_policy=hypothesis.unseen_color_policy,
    )


def _hypothesis_payload(hypothesis: TransformHypothesis) -> dict[str, object]:
    return {
        "color_map": [list(pair) for pair in hypothesis.color_map],
        "demonstration_fit": hypothesis.demonstration_fit,
        "generator_version": hypothesis.generator_version,
        "geometry_complexity": hypothesis.geometry_complexity,
        "geometry_id": hypothesis.geometry_id,
        "non_identity_assignment_count": hypothesis.non_identity_assignment_count,
        "schema_version": hypothesis.schema_version,
        "task_id": hypothesis.task_id,
        "unseen_color_policy": hypothesis.unseen_color_policy,
    }


def _make_hypothesis(
    *,
    task_id: str,
    geometry_id: str,
    geometry_complexity: int,
    color_map: tuple[tuple[int, int], ...],
) -> TransformHypothesis:
    non_identity = sum(1 for source, destination in color_map if source != destination)
    draft = TransformHypothesis(
        schema_version=SCHEMA_VERSION,
        hypothesis_id="",
        task_id=task_id,
        geometry_id=geometry_id,
        geometry_complexity=geometry_complexity,
        color_map=color_map,
        unseen_color_policy=UNSEEN_COLOR_POLICY,
        non_identity_assignment_count=non_identity,
        demonstration_fit="exact",
        generator_version=GENERATOR_VERSION,
    )
    hypothesis_id = content_sha256(
        HYPOTHESIS_DOMAIN, SCHEMA_VERSION, _hypothesis_payload(draft)
    )
    return TransformHypothesis(
        schema_version=draft.schema_version,
        hypothesis_id=hypothesis_id,
        task_id=draft.task_id,
        geometry_id=draft.geometry_id,
        geometry_complexity=draft.geometry_complexity,
        color_map=draft.color_map,
        unseen_color_policy=draft.unseen_color_policy,
        non_identity_assignment_count=draft.non_identity_assignment_count,
        demonstration_fit=draft.demonstration_fit,
        generator_version=draft.generator_version,
    )


def infer_exact_hypotheses(task: Task) -> tuple[TransformHypothesis, ...]:
    """Infer from training demonstrations only. The test field is not read."""

    if not isinstance(task, Task):
        raise ArcValidationError("hypothesis inference accepts a challenge Task only")
    complexity = dict(GEOMETRY_COMPLEXITY)
    retained: list[TransformHypothesis] = []
    for geometry_id in geometry_ids():
        transformed = tuple(
            apply_geometry(geometry_id, pair.input) for pair in task.train
        )
        outputs = tuple(pair.output for pair in task.train)
        if any(_shape(left) != _shape(right) for left, right in zip(transformed, outputs, strict=True)):
            continue
        color_map = infer_color_map(transformed, outputs)
        if color_map is None:
            continue
        hypothesis = _make_hypothesis(
            task_id=task.task_id,
            geometry_id=geometry_id,
            geometry_complexity=complexity[geometry_id],
            color_map=color_map,
        )
        if any(
            apply_hypothesis(hypothesis, pair.input) != pair.output for pair in task.train
        ):
            continue
        retained.append(hypothesis)
    return tuple(retained)


def rank_hypotheses(
    hypotheses: tuple[TransformHypothesis, ...],
) -> tuple[TransformHypothesis, ...]:
    """Fewer recolors, then simpler geometry, then geometry ID."""

    return tuple(
        sorted(
            hypotheses,
            key=lambda item: (
                item.non_identity_assignment_count,
                item.geometry_complexity,
                item.geometry_id,
            ),
        )
    )
