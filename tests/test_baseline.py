"""Synthetic baseline and pipeline tests."""

from __future__ import annotations

import inspect
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from arc_solver.baseline import (
    BaselineSettings,
    generate_task,
    identity_grid,
    rotate_180,
    run_split,
)
from arc_solver.submission import submission_from_bytes, validate_submission
from arc_solver.types import (
    ArcValidationError,
    Task,
    TaskSolutions,
    TestInput,
    TrainPair,
)


def g(*rows: tuple[int, ...]) -> tuple[tuple[int, ...], ...]:
    return tuple(rows)


SETTINGS = BaselineSettings(
    config_id="config",
    generator_id="phase1.baseline.identity_rotate180.v1",
    seed=0,
    round_index=0,
    budget=(("candidates", 2),),
    provenance=(("evidence_class", "development"),),
)


def make_task(task_id: str, tests: list[tuple[tuple[int, ...], ...]]) -> Task:
    return Task(
        task_id=task_id,
        train=(TrainPair(g((1, 0)), g((0, 1))),),
        test=tuple(TestInput(item) for item in tests),
    )


class BaselineTests(unittest.TestCase):
    def test_identity_and_rotation(self) -> None:
        grid = g((1, 2), (3, 4))
        self.assertEqual(identity_grid(grid), grid)
        self.assertEqual(rotate_180(grid), g((4, 3), (2, 1)))

    def test_symmetric_grid_may_match_identity(self) -> None:
        grid = g((1, 0, 1), (0, 2, 0), (1, 0, 1))
        self.assertEqual(rotate_180(grid), identity_grid(grid))

    def test_input_is_not_mutated(self) -> None:
        raw = [[1, 2], [3, 4]]
        snapshot = [[1, 2], [3, 4]]
        with self.assertRaises(ArcValidationError):
            identity_grid(raw)  # type: ignore[arg-type]
        with self.assertRaises(ArcValidationError):
            rotate_180(raw)  # type: ignore[arg-type]
        self.assertEqual(raw, snapshot)
        grid = g((1, 2), (3, 4))
        identity_grid(grid)
        rotate_180(grid)
        self.assertEqual(grid, g((1, 2), (3, 4)))

    def test_repeated_generation_is_identical(self) -> None:
        task = make_task("0000000a", [g((1, 2), (3, 4)), g((5,))])
        first = generate_task(task, SETTINGS)
        second = generate_task(task, SETTINGS)
        self.assertEqual(
            [item.proposal_1.proposal_id for item in first],
            [item.proposal_1.proposal_id for item in second],
        )
        self.assertEqual(
            [item.proposal_2.proposal_id for item in first],
            [item.proposal_2.proposal_id for item in second],
        )
        self.assertEqual(first[0].prediction_1.grid, g((1, 2), (3, 4)))
        self.assertEqual(first[0].prediction_2.grid, g((4, 3), (2, 1)))

    def test_generation_signature_has_no_solution_parameter(self) -> None:
        self.assertNotIn("solution", inspect.signature(generate_task).parameters)
        self.assertNotIn("solutions", inspect.signature(generate_task).parameters)

    def test_malformed_grid_fails(self) -> None:
        with self.assertRaises(ArcValidationError):
            rotate_180(g())  # type: ignore[arg-type]

    def test_pipeline_scores_after_submission_validation(self) -> None:
        tasks = [
            make_task("00000001", [g((1, 2), (3, 4))]),
            make_task("00000002", [g((1, 0, 1), (0, 2, 0), (1, 0, 1)), g((7,))]),
        ]
        solutions = [
            TaskSolutions("00000001", (g((4, 3), (2, 1)),)),
            TaskSolutions("00000002", (g((1, 0, 1), (0, 2, 0), (1, 0, 1)), g((8,)))),
        ]
        result = run_split(tasks, solutions, SETTINGS)
        parsed = submission_from_bytes(result.submission_bytes)
        validate_submission(parsed, tasks)
        self.assertEqual(result.score.score_ratio, "2/3")
        self.assertEqual(result.score.numerator, 2)
        self.assertEqual(result.score.denominator, 3)
        matches = [item.ranking_features for item in result.evaluations]
        self.assertEqual(matches[0], (("exact_match", 0),))
        self.assertEqual(matches[1], (("exact_match", 1),))
        self.assertTrue(all(item.status == "success" for item in result.evaluations))
        self.assertEqual(result.proposals[0].proposal_id, generate_task(tasks[0], SETTINGS)[0].proposal_1.proposal_id)


if __name__ == "__main__":
    unittest.main()
