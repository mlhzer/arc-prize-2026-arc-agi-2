"""Identity and 180-degree-rotation baseline.

``attempt_1`` copies the test input. ``attempt_2`` rotates that grid 180
degrees. Rotation is a distinct algorithm; a rotationally symmetric input may
legitimately make the two grids equal. Neither function mutates its input,
and neither reads a known test output.
"""

from __future__ import annotations

from dataclasses import dataclass

from arc_solver.scoring import LabeledAttempt, ScoreReport, score_labeled_attempts
from arc_solver.submission import build_submission, serialize_submission, validate_submission
from arc_solver.types import (
    ArcValidationError,
    CandidateEvaluation,
    CandidatePrediction,
    Grid,
    Proposal,
    Task,
    TaskSolutions,
    make_direct_grid_proposal,
    make_evaluation,
    make_prediction,
    validate_grid,
)


IDENTITY_ALGORITHM = "identity"
IDENTITY_VERSION = "1"
ROTATE_180_ALGORITHM = "rotate_180"
ROTATE_180_VERSION = "1"
GENERATOR_ID = "phase1.baseline.identity_rotate180.v1"
REPRESENTATION_VERSION = "phase1.direct_grid.v1"
IR_VERSION = "none"


@dataclass(frozen=True, slots=True)
class BaselineSettings:
    config_id: str
    generator_id: str
    seed: int
    round_index: int
    budget: tuple[tuple[str, int], ...]
    provenance: tuple[tuple[str, str], ...]
    representation_version: str = REPRESENTATION_VERSION
    ir_version: str = IR_VERSION


@dataclass(frozen=True, slots=True)
class GeneratedTest:
    proposal_1: Proposal
    proposal_2: Proposal
    prediction_1: CandidatePrediction
    prediction_2: CandidatePrediction


@dataclass(frozen=True, slots=True)
class BaselineRun:
    generated: tuple[tuple[GeneratedTest, ...], ...]
    proposals: tuple[Proposal, ...]
    predictions: tuple[CandidatePrediction, ...]
    evaluations: tuple[CandidateEvaluation, ...]
    submission_document: dict
    submission_bytes: bytes
    score: ScoreReport


def _require_grid(grid: Grid) -> Grid:
    if not isinstance(grid, tuple):
        raise ArcValidationError(
            "baseline input must already be a validated immutable grid"
        )
    checked = validate_grid(grid)
    if checked != grid:
        raise ArcValidationError(
            "baseline input must already be a validated immutable grid"
        )
    return grid


def identity_grid(grid: Grid) -> Grid:
    checked = _require_grid(grid)
    return tuple(checked)


def rotate_180(grid: Grid) -> Grid:
    checked = _require_grid(grid)
    return tuple(tuple(reversed(row)) for row in reversed(checked))


def _proposal(
    task: Task,
    test_index: int,
    grid: Grid,
    settings: BaselineSettings,
    *,
    attempt_role: str,
    algorithm: str,
    algorithm_version: str,
) -> Proposal:
    return make_direct_grid_proposal(
        task_id=task.task_id,
        test_index=test_index,
        grid=grid,
        generator_id=settings.generator_id,
        config_id=settings.config_id,
        seed=settings.seed,
        round_index=settings.round_index,
        budget=dict(settings.budget),
        representation_version=settings.representation_version,
        ir_version=settings.ir_version,
        provenance=dict(settings.provenance),
        attempt_role=attempt_role,
        algorithm=algorithm,
        algorithm_version=algorithm_version,
    )


def generate_task(task: Task, settings: BaselineSettings) -> tuple[GeneratedTest, ...]:
    if not isinstance(task, Task):
        raise ArcValidationError("baseline generation accepts a challenge Task only")
    generated: list[GeneratedTest] = []
    for test_index, test_input in enumerate(task.test):
        attempt_1 = identity_grid(test_input.input)
        attempt_2 = rotate_180(test_input.input)
        proposal_1 = _proposal(
            task,
            test_index,
            attempt_1,
            settings,
            attempt_role="attempt_1",
            algorithm=IDENTITY_ALGORITHM,
            algorithm_version=IDENTITY_VERSION,
        )
        proposal_2 = _proposal(
            task,
            test_index,
            attempt_2,
            settings,
            attempt_role="attempt_2",
            algorithm=ROTATE_180_ALGORITHM,
            algorithm_version=ROTATE_180_VERSION,
        )
        generated.append(
            GeneratedTest(
                proposal_1=proposal_1,
                proposal_2=proposal_2,
                prediction_1=make_prediction(proposal_1),
                prediction_2=make_prediction(proposal_2),
            )
        )
    return tuple(generated)


def assemble_run(
    tasks: tuple[Task, ...] | list[Task],
    generated_by_task: tuple[tuple[GeneratedTest, ...], ...] | list[tuple[GeneratedTest, ...]],
    solutions: tuple[TaskSolutions, ...] | list[TaskSolutions],
) -> BaselineRun:
    """Validate a submission from existing attempts, then apply labels."""

    task_tuple = tuple(tasks)
    generated_tuple = tuple(tuple(group) for group in generated_by_task)
    if len(task_tuple) != len(generated_tuple):
        raise ArcValidationError("generated attempts do not cover the challenge tasks")
    attempts: dict[tuple[str, int], tuple[Grid, Grid]] = {}
    proposals: list[Proposal] = []
    predictions: list[CandidatePrediction] = []
    for task, generated in zip(task_tuple, generated_tuple, strict=True):
        if len(generated) != len(task.test):
            raise ArcValidationError(
                f"{task.task_id} attempt count does not match its test inputs"
            )
        for test_index, item in enumerate(generated):
            attempts[task.task_id, test_index] = (
                item.prediction_1.grid,
                item.prediction_2.grid,
            )
            proposals.extend((item.proposal_1, item.proposal_2))
            predictions.extend((item.prediction_1, item.prediction_2))
    document = build_submission(task_tuple, attempts)
    submission_bytes = serialize_submission(document)
    validate_submission(document, task_tuple)

    solution_tuple = tuple(solutions)
    if [task.task_id for task in task_tuple] != [item.task_id for item in solution_tuple]:
        raise ArcValidationError(
            "solution task IDs or order do not match the generated split"
        )
    rows: list[LabeledAttempt] = []
    evaluations: list[CandidateEvaluation] = []
    for task, solution, generated in zip(
        task_tuple, solution_tuple, generated_tuple, strict=True
    ):
        if len(solution.outputs) != len(generated):
            raise ArcValidationError(
                f"{task.task_id} solution count does not match generated attempts"
            )
        for item, solution_grid in zip(generated, solution.outputs, strict=True):
            rows.append(
                LabeledAttempt(
                    task_id=task.task_id,
                    test_index=item.prediction_1.test_index,
                    attempt_1=item.prediction_1.grid,
                    attempt_2=item.prediction_2.grid,
                    solution=solution_grid,
                )
            )
            evaluations.append(
                make_evaluation(
                    proposal=item.proposal_1,
                    prediction=item.prediction_1,
                    status="success",
                    selected_attempt="attempt_1",
                    exact_match=int(item.prediction_1.grid == solution_grid),
                )
            )
            evaluations.append(
                make_evaluation(
                    proposal=item.proposal_2,
                    prediction=item.prediction_2,
                    status="success",
                    selected_attempt="attempt_2",
                    exact_match=int(item.prediction_2.grid == solution_grid),
                )
            )
    return BaselineRun(
        generated=generated_tuple,
        proposals=tuple(proposals),
        predictions=tuple(predictions),
        evaluations=tuple(evaluations),
        submission_document=document,
        submission_bytes=submission_bytes,
        score=score_labeled_attempts(rows),
    )


def run_split(
    tasks: tuple[Task, ...] | list[Task],
    solutions: tuple[TaskSolutions, ...] | list[TaskSolutions],
    settings: BaselineSettings,
) -> BaselineRun:
    """Generate from challenges, validate the submission, then score labels."""

    task_tuple = tuple(tasks)
    generated = tuple(generate_task(task, settings) for task in task_tuple)
    return assemble_run(task_tuple, generated, solutions)
