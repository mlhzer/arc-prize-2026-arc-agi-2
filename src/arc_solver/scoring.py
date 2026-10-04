"""Official per-test-output pass@2 scoring.

One scoring unit is one task test output. The output scores 1 when either
attempt exactly equals the known solution. The reported score is the mean
over evaluated outputs, expressed as numerator/denominator.
"""

from __future__ import annotations

from dataclasses import dataclass

from arc_solver.types import ArcValidationError, Grid


@dataclass(frozen=True, slots=True)
class LabeledAttempt:
    task_id: str
    test_index: int
    attempt_1: Grid
    attempt_2: Grid
    solution: Grid


@dataclass(frozen=True, slots=True)
class OutputScore:
    task_id: str
    test_index: int
    correct: int


@dataclass(frozen=True, slots=True)
class ScoreReport:
    numerator: int
    denominator: int
    score_ratio: str
    output_scores: tuple[OutputScore, ...]
    whole_task_numerator: int
    whole_task_denominator: int


def score_ratio(numerator: int, denominator: int) -> str:
    return f"{numerator}/{denominator}"


def attempt_matches(attempt_1: Grid, attempt_2: Grid, solution: Grid) -> int:
    if attempt_1 == solution or attempt_2 == solution:
        return 1
    return 0


def score_labeled_attempts(rows: tuple[LabeledAttempt, ...] | list[LabeledAttempt]) -> ScoreReport:
    if not rows:
        raise ArcValidationError("refusing to score zero task test outputs")
    seen: dict[str, int] = {}
    previous_task: str | None = None
    output_scores: list[OutputScore] = []
    numerator = 0
    task_order: list[str] = []
    for row in rows:
        if row.task_id != previous_task:
            if row.task_id in seen:
                raise ArcValidationError(
                    f"{row.task_id} outputs must be contiguous and ordered"
                )
            if row.test_index != 0:
                raise ArcValidationError(
                    f"{row.task_id} test indexes must start at 0"
                )
            task_order.append(row.task_id)
            seen[row.task_id] = 1
            previous_task = row.task_id
        else:
            expected = seen[row.task_id]
            if row.test_index != expected:
                raise ArcValidationError(
                    f"{row.task_id} test indexes must be contiguous and ordered"
                )
            seen[row.task_id] = expected + 1
        correct = attempt_matches(row.attempt_1, row.attempt_2, row.solution)
        numerator += correct
        output_scores.append(
            OutputScore(task_id=row.task_id, test_index=row.test_index, correct=correct)
        )
    denominator = len(rows)
    correct_by_task = {task_id: [] for task_id in task_order}
    for item in output_scores:
        correct_by_task[item.task_id].append(item.correct)
    whole_task_numerator = sum(
        1 for bits in correct_by_task.values() if all(bit == 1 for bit in bits)
    )
    return ScoreReport(
        numerator=numerator,
        denominator=denominator,
        score_ratio=score_ratio(numerator, denominator),
        output_scores=tuple(output_scores),
        whole_task_numerator=whole_task_numerator,
        whole_task_denominator=len(task_order),
    )
