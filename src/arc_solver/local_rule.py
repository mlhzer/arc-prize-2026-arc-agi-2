"""Repeated radius-1 neighbourhood rules after one shared D4 geometry.

A non-identity output is learned only for a 3x3 signature that occurs at
least twice and always has the same target colour. A signature seen once
must keep its centre colour. There is no separate colour-map stage.
"""

from __future__ import annotations

from dataclasses import dataclass

from arc_solver.canon import SCHEMA_VERSION, content_sha256
from arc_solver.transforms import GEOMETRY_COMPLEXITY, apply_geometry, geometry_ids
from arc_solver.types import ArcValidationError, Grid, Task, validate_grid


GENERATOR_VERSION = "phase2.repeated_local_rule_search.v5"
RANKING_VERSION = "phase2.rank.repeated_local_rule.v5"
HYPOTHESIS_DOMAIN = "arc.phase2.local_rule_hypothesis"
OUTSIDE = -1
NEIGHBOURHOOD_OFFSETS: tuple[tuple[int, int], ...] = (
    (-1, -1),
    (-1, 0),
    (-1, 1),
    (0, -1),
    (0, 0),
    (0, 1),
    (1, -1),
    (1, 0),
    (1, 1),
)


@dataclass(frozen=True, slots=True)
class LocalRuleHypothesis:
    schema_version: int
    hypothesis_id: str
    task_id: str
    geometry_id: str
    geometry_complexity: int
    rules: tuple[tuple[tuple[int, ...], int], ...]
    rule_count: int
    demonstration_fit: str
    generator_version: str


@dataclass(frozen=True, slots=True)
class LocalRuleResult:
    hypotheses: tuple[LocalRuleHypothesis, ...]
    dimension_rejected: int
    rule_rejected: int
    unique_signatures: int
    recurring_signatures: int
    learned_rules: int


def _shape(grid: Grid) -> tuple[int, int]:
    return len(grid), len(grid[0])


def neighbourhood_signature(grid: Grid, row_index: int, column_index: int) -> tuple[int, ...]:
    """Nine colour IDs in row-major order. Outside cells are the sentinel -1."""

    height, width = _shape(grid)
    values: list[int] = []
    for row_offset, column_offset in NEIGHBOURHOOD_OFFSETS:
        row = row_index + row_offset
        column = column_index + column_offset
        if 0 <= row < height and 0 <= column < width:
            values.append(grid[row][column])
        else:
            values.append(OUTSIDE)
    return tuple(values)


def apply_local_rule(hypothesis: LocalRuleHypothesis, grid: Grid) -> Grid:
    transformed = apply_geometry(hypothesis.geometry_id, grid)
    mapping = {signature: colour for signature, colour in hypothesis.rules}
    painted = tuple(
        tuple(
            mapping.get(neighbourhood_signature(transformed, row_index, column_index), cell)
            for column_index, cell in enumerate(row)
        )
        for row_index, row in enumerate(transformed)
    )
    return validate_grid(painted)


def _payload(hypothesis: LocalRuleHypothesis) -> dict[str, object]:
    return {
        "demonstration_fit": hypothesis.demonstration_fit,
        "generator_version": hypothesis.generator_version,
        "geometry_complexity": hypothesis.geometry_complexity,
        "geometry_id": hypothesis.geometry_id,
        "rule_count": hypothesis.rule_count,
        "rules": [[list(signature), colour] for signature, colour in hypothesis.rules],
        "schema_version": hypothesis.schema_version,
        "task_id": hypothesis.task_id,
    }


def _make(
    *,
    task_id: str,
    geometry_id: str,
    geometry_complexity: int,
    rules: tuple[tuple[tuple[int, ...], int], ...],
) -> LocalRuleHypothesis:
    draft = LocalRuleHypothesis(
        schema_version=SCHEMA_VERSION,
        hypothesis_id="",
        task_id=task_id,
        geometry_id=geometry_id,
        geometry_complexity=geometry_complexity,
        rules=rules,
        rule_count=len(rules),
        demonstration_fit="exact",
        generator_version=GENERATOR_VERSION,
    )
    hypothesis_id = content_sha256(HYPOTHESIS_DOMAIN, SCHEMA_VERSION, _payload(draft))
    return LocalRuleHypothesis(
        schema_version=draft.schema_version,
        hypothesis_id=hypothesis_id,
        task_id=draft.task_id,
        geometry_id=draft.geometry_id,
        geometry_complexity=draft.geometry_complexity,
        rules=draft.rules,
        rule_count=draft.rule_count,
        demonstration_fit=draft.demonstration_fit,
        generator_version=draft.generator_version,
    )


def _rules_for_geometry(
    transformed: tuple[Grid, ...],
    outputs: tuple[Grid, ...],
) -> tuple[tuple[tuple[int, ...], int], ...] | None:
    occurrences: dict[tuple[int, ...], list[int]] = {}
    for grid, output in zip(transformed, outputs, strict=True):
        for row_index, row in enumerate(grid):
            for column_index, _cell in enumerate(row):
                signature = neighbourhood_signature(grid, row_index, column_index)
                occurrences.setdefault(signature, []).append(output[row_index][column_index])
    rules: list[tuple[tuple[int, ...], int]] = []
    for signature in sorted(occurrences):
        colours = occurrences[signature]
        centre = signature[4]
        if len(colours) >= 2:
            agreed = colours[0]
            if any(colour != agreed for colour in colours):
                return None
            if agreed != centre:
                rules.append((signature, agreed))
        elif colours[0] != centre:
            return None
    return tuple(rules)


def infer_local_rules(task: Task) -> LocalRuleResult:
    """Infer from training demonstrations only. Test inputs are not read."""

    if not isinstance(task, Task):
        raise ArcValidationError("local-rule inference accepts a challenge Task only")
    complexity = dict(GEOMETRY_COMPLEXITY)
    found: dict[str, LocalRuleHypothesis] = {}
    dimension_rejected = 0
    rule_rejected = 0
    unique_signatures = 0
    recurring_signatures = 0
    learned_rules = 0
    outputs = tuple(pair.output for pair in task.train)
    for geometry_id in geometry_ids():
        transformed = tuple(apply_geometry(geometry_id, pair.input) for pair in task.train)
        if any(_shape(left) != _shape(right) for left, right in zip(transformed, outputs, strict=True)):
            dimension_rejected += 1
            continue
        occurrences: dict[tuple[int, ...], int] = {}
        for grid in transformed:
            for row_index, row in enumerate(grid):
                for column_index, _cell in enumerate(row):
                    signature = neighbourhood_signature(grid, row_index, column_index)
                    occurrences[signature] = occurrences.get(signature, 0) + 1
        unique_signatures += len(occurrences)
        recurring_signatures += sum(1 for count in occurrences.values() if count >= 2)
        rules = _rules_for_geometry(transformed, outputs)
        if rules is None:
            rule_rejected += 1
            continue
        hypothesis = _make(
            task_id=task.task_id,
            geometry_id=geometry_id,
            geometry_complexity=complexity[geometry_id],
            rules=rules,
        )
        if any(apply_local_rule(hypothesis, pair.input) != pair.output for pair in task.train):
            rule_rejected += 1
            continue
        found[hypothesis.hypothesis_id] = hypothesis
        learned_rules += hypothesis.rule_count
    ranked = rank_local_rules(tuple(found.values()))
    return LocalRuleResult(
        hypotheses=ranked,
        dimension_rejected=dimension_rejected,
        rule_rejected=rule_rejected,
        unique_signatures=unique_signatures,
        recurring_signatures=recurring_signatures,
        learned_rules=learned_rules,
    )


def rank_local_rules(
    hypotheses: tuple[LocalRuleHypothesis, ...],
) -> tuple[LocalRuleHypothesis, ...]:
    return tuple(
        sorted(
            hypotheses,
            key=lambda item: (
                item.rule_count,
                item.geometry_complexity,
                item.geometry_id,
                item.rules,
            ),
        )
    )


def select_local_rule_attempts(
    grid: Grid,
    ranked: tuple[LocalRuleHypothesis, ...],
) -> tuple[Grid, Grid, tuple[str, str], int, str]:
    from arc_solver.baseline import identity_grid, rotate_180

    distinct: list[tuple[Grid, str]] = []
    for hypothesis in ranked:
        produced = validate_grid(apply_local_rule(hypothesis, grid))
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
