"""Phase-2 exact-fit search and unchanged Phase-1 pair fallback.

No test solution is read here. Ranking and deduplication use only training
fits and the grids produced for the current test input.
"""

from __future__ import annotations

from dataclasses import dataclass

from arc_solver.baseline import (
    IDENTITY_ALGORITHM,
    IDENTITY_VERSION,
    ROTATE_180_ALGORITHM,
    ROTATE_180_VERSION,
    BaselineSettings,
    generate_task,
    identity_grid,
    rotate_180,
)
from arc_solver.hypothesis import (
    GENERATOR_VERSION,
    RANKING_VERSION,
    TransformHypothesis,
    apply_hypothesis,
    infer_exact_hypotheses,
    rank_hypotheses,
)
from arc_solver.scoring import LabeledAttempt, ScoreReport, score_labeled_attempts
from arc_solver.types import (
    ArcValidationError,
    Grid,
    Task,
    TaskSolutions,
    make_direct_grid_proposal,
    make_prediction,
    validate_grid,
)


PAIR_SELECTION_VERSION = "phase2.pair_selection.v1"


@dataclass(frozen=True, slots=True)
class SelectedAttempts:
    task_id: str
    test_index: int
    attempt_1: Grid
    attempt_2: Grid
    attempt_sources: tuple[str, str]
    hypothesis_count: int
    distinct_hypothesis_grids: int
    selection: str


@dataclass(frozen=True, slots=True)
class TaskSearch:
    task_id: str
    hypotheses: tuple[TransformHypothesis, ...]
    attempts: tuple[SelectedAttempts, ...]


@dataclass(frozen=True, slots=True)
class ScoredArm:
    score: ScoreReport
    correct: tuple[int, ...]


@dataclass(frozen=True, slots=True)
class Comparison:
    baseline: ScoredArm
    intervention: ScoredArm
    searches: tuple[TaskSearch, ...]
    new_solves: int
    regressions: int
    delta: int
    oracle_hits: int
    outputs_with_hypothesis: int
    tasks_with_hypothesis: int
    tasks_with_two_hypotheses: int
    hypothesis_histogram: tuple[tuple[str, int], ...]
    selection_counts: tuple[tuple[str, int], ...]


def _fallback_pair(grid: Grid) -> tuple[Grid, Grid]:
    return identity_grid(grid), rotate_180(grid)


def select_attempts(
    grid: Grid,
    ranked: tuple[TransformHypothesis, ...],
) -> tuple[Grid, Grid, tuple[str, str], int, str]:
    distinct: list[tuple[Grid, str]] = []
    for hypothesis in ranked:
        produced = validate_grid(apply_hypothesis(hypothesis, grid))
        if all(produced != previous for previous, _source in distinct):
            distinct.append((produced, hypothesis.hypothesis_id))
    if len(distinct) >= 2:
        return (
            distinct[0][0],
            distinct[1][0],
            (distinct[0][1], distinct[1][1]),
            len(distinct),
            "two_hypotheses",
        )
    identity, rotated = _fallback_pair(grid)
    if len(distinct) == 1:
        attempt_1 = distinct[0][0]
        if identity != attempt_1:
            attempt_2 = identity
            source_2 = "phase1:identity"
        else:
            attempt_2 = rotated
            source_2 = "phase1:rotate_180"
        return (
            attempt_1,
            attempt_2,
            (distinct[0][1], source_2),
            1,
            "one_hypothesis_plus_fallback",
        )
    return identity, rotated, ("phase1:identity", "phase1:rotate_180"), 0, "baseline_fallback"


def search_task(task: Task) -> TaskSearch:
    if not isinstance(task, Task):
        raise ArcValidationError("search accepts a challenge Task only")
    ranked = rank_hypotheses(infer_exact_hypotheses(task))
    attempts: list[SelectedAttempts] = []
    for test_index, test_input in enumerate(task.test):
        attempt_1, attempt_2, sources, distinct_count, selection = select_attempts(
            test_input.input, ranked
        )
        attempts.append(
            SelectedAttempts(
                task_id=task.task_id,
                test_index=test_index,
                attempt_1=attempt_1,
                attempt_2=attempt_2,
                attempt_sources=sources,
                hypothesis_count=len(ranked),
                distinct_hypothesis_grids=distinct_count,
                selection=selection,
            )
        )
    return TaskSearch(task_id=task.task_id, hypotheses=ranked, attempts=tuple(attempts))


def search_tasks(tasks: tuple[Task, ...] | list[Task]) -> tuple[TaskSearch, ...]:
    return tuple(search_task(task) for task in tasks)


def _score_rows(rows: list[LabeledAttempt]) -> ScoredArm:
    report = score_labeled_attempts(rows)
    return ScoredArm(
        score=report,
        correct=tuple(item.correct for item in report.output_scores),
    )


def score_generated(
    tasks: tuple[Task, ...] | list[Task],
    searches: tuple[TaskSearch, ...] | list[TaskSearch],
    baseline_generated,
    solutions: tuple[TaskSolutions, ...] | list[TaskSolutions],
) -> Comparison:
    task_tuple = tuple(tasks)
    searches = tuple(searches)
    baseline_generated = tuple(baseline_generated)
    solution_tuple = tuple(solutions)
    if [task.task_id for task in task_tuple] != [item.task_id for item in solution_tuple]:
        raise ArcValidationError("baseline and intervention must share task order")
    baseline_rows: list[LabeledAttempt] = []
    intervention_rows: list[LabeledAttempt] = []
    for task, solution, generated, search in zip(
        task_tuple, solution_tuple, baseline_generated, searches, strict=True
    ):
        if len(solution.outputs) != len(task.test) or len(search.attempts) != len(task.test):
            raise ArcValidationError(f"{task.task_id} output count does not match test inputs")
        for index, solution_grid in enumerate(solution.outputs):
            baseline_rows.append(
                LabeledAttempt(
                    task.task_id,
                    index,
                    generated[index].prediction_1.grid,
                    generated[index].prediction_2.grid,
                    solution_grid,
                )
            )
            attempt = search.attempts[index]
            intervention_rows.append(
                LabeledAttempt(
                    task.task_id,
                    index,
                    attempt.attempt_1,
                    attempt.attempt_2,
                    solution_grid,
                )
            )
    baseline = _score_rows(baseline_rows)
    intervention = _score_rows(intervention_rows)
    new_solves = 0
    regressions = 0
    for base, trial in zip(baseline.correct, intervention.correct, strict=True):
        if trial == 1 and base == 0:
            new_solves += 1
        elif trial == 0 and base == 1:
            regressions += 1
    delta = intervention.score.numerator - baseline.score.numerator
    if delta != new_solves - regressions:
        raise ArcValidationError("pass@2 delta does not match new solves minus regressions")
    histogram = {str(count): 0 for count in range(9)}
    tasks_with_hypothesis = 0
    tasks_with_two = 0
    outputs_with_hypothesis = 0
    oracle_hits = 0
    selection_counts = {
        "baseline_fallback": 0,
        "one_hypothesis_plus_fallback": 0,
        "two_hypotheses": 0,
    }
    for task, solution, search in zip(task_tuple, solution_tuple, searches, strict=True):
        count = len(search.hypotheses)
        histogram[str(count)] += 1
        if count >= 1:
            tasks_with_hypothesis += 1
        if count >= 2:
            tasks_with_two += 1
        for attempt, solution_grid in zip(search.attempts, solution.outputs, strict=True):
            if attempt.hypothesis_count >= 1:
                outputs_with_hypothesis += 1
            selection_counts[attempt.selection] += 1
            test_input = task.test[attempt.test_index].input
            if any(
                apply_hypothesis(hypothesis, test_input) == solution_grid
                for hypothesis in search.hypotheses
            ):
                oracle_hits += 1
    return Comparison(
        baseline=baseline,
        intervention=intervention,
        searches=searches,
        new_solves=new_solves,
        regressions=regressions,
        delta=delta,
        oracle_hits=oracle_hits,
        outputs_with_hypothesis=outputs_with_hypothesis,
        tasks_with_hypothesis=tasks_with_hypothesis,
        tasks_with_two_hypotheses=tasks_with_two,
        hypothesis_histogram=tuple(histogram.items()),
        selection_counts=tuple(selection_counts.items()),
    )


def compare_on_tasks(
    tasks: tuple[Task, ...] | list[Task],
    solutions: tuple[TaskSolutions, ...] | list[TaskSolutions],
    settings: BaselineSettings,
) -> Comparison:
    task_tuple = tuple(tasks)
    searches = search_tasks(task_tuple)
    baseline_generated = tuple(generate_task(task, settings) for task in task_tuple)
    return score_generated(task_tuple, searches, baseline_generated, solutions)


def _source_fields(search: TaskSearch, source: str) -> tuple[str, str, dict[str, str]]:
    if source.startswith("phase1:"):
        algorithm = IDENTITY_ALGORITHM if source == "phase1:identity" else ROTATE_180_ALGORITHM
        version = IDENTITY_VERSION if algorithm == IDENTITY_ALGORITHM else ROTATE_180_VERSION
        return algorithm, version, {"source": "phase1.baseline.identity_rotate180.v1"}
    hypothesis = next(item for item in search.hypotheses if item.hypothesis_id == source)
    return (
        hypothesis.geometry_id,
        GENERATOR_VERSION,
        {
            "color_map": ",".join(f"{src}:{dst}" for src, dst in hypothesis.color_map),
            "demonstration_fit": hypothesis.demonstration_fit,
            "geometry_id": hypothesis.geometry_id,
            "hypothesis_id": hypothesis.hypothesis_id,
            "unseen_color_policy": hypothesis.unseen_color_policy,
        },
    )


def intervention_records(search: TaskSearch, *, config_id: str):
    """Direct-grid proposals for the two selected attempts. Labels are not used."""

    records = []
    for attempt in search.attempts:
        for role, grid, source in (
            ("attempt_1", attempt.attempt_1, attempt.attempt_sources[0]),
            ("attempt_2", attempt.attempt_2, attempt.attempt_sources[1]),
        ):
            algorithm, version, provenance = _source_fields(search, source)
            provenance = {
                **provenance,
                "pair_selection_version": PAIR_SELECTION_VERSION,
                "ranking_version": RANKING_VERSION,
                "selection": attempt.selection,
            }
            generator_id = (
                "phase1.baseline.identity_rotate180.v1"
                if source.startswith("phase1:")
                else GENERATOR_VERSION
            )
            proposal = make_direct_grid_proposal(
                task_id=attempt.task_id,
                test_index=attempt.test_index,
                grid=grid,
                generator_id=generator_id,
                config_id=config_id,
                seed=0,
                round_index=0,
                budget={"attempts": 2, "geometries": 8},
                representation_version="phase2.transform_hypothesis.v1",
                ir_version="none",
                provenance=provenance,
                attempt_role=role,
                algorithm=algorithm,
                algorithm_version=version,
            )
            records.append((proposal, make_prediction(proposal)))
    return tuple(records)
