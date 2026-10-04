"""Synthetic tests for grids, records, canonical IDs, and loaders."""

from __future__ import annotations

import dataclasses
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from arc_solver.canon import SCHEMA_VERSION, content_sha256
from arc_solver.io import (
    align_tasks_and_solutions,
    solutions_from_document,
    tasks_from_document,
)
from arc_solver.types import (
    ArcValidationError,
    Task,
    TestInput,
    TrainPair,
    grid_sha256,
    make_direct_grid_proposal,
    make_evaluation,
    make_prediction,
    validate_grid,
    validate_task_id,
)


def g(*rows: tuple[int, ...]) -> tuple[tuple[int, ...], ...]:
    return tuple(rows)


class GridTests(unittest.TestCase):
    def test_valid_grid_is_immutable_tuple(self) -> None:
        grid = validate_grid([[1, 2], [3, 4]])
        self.assertEqual(grid, g((1, 2), (3, 4)))
        self.assertIsInstance(grid[0], tuple)

    def test_dimension_bounds(self) -> None:
        validate_grid([[1]])
        validate_grid([[0] * 30] * 30)
        with self.assertRaises(ArcValidationError):
            validate_grid([[1] * 31])
        with self.assertRaises(ArcValidationError):
            validate_grid([[1]] * 31)

    def test_invalid_grid_classes(self) -> None:
        cases = [
            [],
            [[]],
            [[1, 2], [3]],
            [[True]],
            [[1.0]],
            [["1"]],
            [[-1]],
            [[10]],
            [[None]],
            1,
            "[[1]]",
        ]
        for case in cases:
            with self.subTest(case=case):
                with self.assertRaises(ArcValidationError):
                    validate_grid(case)

    def test_boolean_is_not_coerced(self) -> None:
        with self.assertRaises(ArcValidationError):
            validate_grid([[False]])

    def test_task_id(self) -> None:
        self.assertEqual(validate_task_id("00dbd492"), "00dbd492")
        for bad in ("00DBD492", "00dbd49", "00dbd4920", "zzzzzzzz", 123):
            with self.subTest(bad=bad):
                with self.assertRaises(ArcValidationError):
                    validate_task_id(bad)


class CanonTests(unittest.TestCase):
    def test_repeated_canonicalization_is_identical(self) -> None:
        left = {"b": 1, "a": [[2, 3], [4, 5]]}
        right = {"a": [[2, 3], [4, 5]], "b": 1}
        first = content_sha256("arc.grid", SCHEMA_VERSION, left)
        second = content_sha256("arc.grid", SCHEMA_VERSION, right)
        self.assertEqual(first, second)
        self.assertEqual(first, content_sha256("arc.grid", SCHEMA_VERSION, left))

    def test_domain_and_schema_are_separated(self) -> None:
        payload = [[1]]
        base = content_sha256("arc.grid", 1, payload)
        self.assertNotEqual(base, content_sha256("arc.proposal", 1, payload))
        self.assertNotEqual(base, content_sha256("arc.grid", 2, payload))

    def test_grid_hash_repeats(self) -> None:
        grid = validate_grid([[1, 2], [3, 4]])
        self.assertEqual(grid_sha256(grid), grid_sha256(grid))


class RecordTests(unittest.TestCase):
    def _proposal(self):
        return make_direct_grid_proposal(
            task_id="00000001",
            test_index=0,
            grid=g((1, 2), (3, 4)),
            generator_id="phase1.baseline.identity_rotate180.v1",
            config_id="config",
            seed=0,
            round_index=0,
            budget={"candidates": 2},
            representation_version="phase1.direct_grid.v1",
            ir_version="none",
            provenance={"evidence_class": "development"},
            attempt_role="attempt_1",
            algorithm="identity",
            algorithm_version="1",
        )

    def test_records_are_frozen_and_repeatable(self) -> None:
        first = self._proposal()
        second = self._proposal()
        self.assertEqual(first.proposal_id, second.proposal_id)
        self.assertFalse(hasattr(first, "status"))
        with self.assertRaises(dataclasses.FrozenInstanceError):
            first.seed = 1  # type: ignore[misc]
        prediction = make_prediction(first)
        again = make_prediction(second)
        self.assertEqual(prediction.prediction_id, again.prediction_id)
        evaluation = make_evaluation(
            proposal=first,
            prediction=prediction,
            status="success",
            selected_attempt="attempt_1",
            exact_match=0,
        )
        self.assertEqual(evaluation.demo_verification, None)
        self.assertNotEqual(evaluation.evaluation_id, prediction.prediction_id)
        self.assertEqual(first.proposal_id, self._proposal().proposal_id)

    def test_task_cannot_gain_an_evaluation_field(self) -> None:
        task = Task(
            task_id="00000001",
            train=(TrainPair(g((1,)), g((1,))),),
            test=(TestInput(g((2,))),),
        )
        with self.assertRaises(dataclasses.FrozenInstanceError):
            task.test = ()  # type: ignore[misc]
        self.assertFalse(hasattr(task, "outputs"))


class LoaderTests(unittest.TestCase):
    def test_valid_documents_preserve_order_and_reject_test_outputs(self) -> None:
        tasks = tasks_from_document(
            {
                "00000002": {
                    "train": [{"input": [[1]], "output": [[1]]}],
                    "test": [{"input": [[2, 3]]}],
                },
                "00000001": {
                    "train": [{"input": [[4]], "output": [[5]]}],
                    "test": [{"input": [[6]]}],
                },
            }
        )
        self.assertEqual([task.task_id for task in tasks], ["00000002", "00000001"])
        with self.assertRaises(ArcValidationError):
            tasks_from_document(
                {
                    "00000001": {
                        "train": [{"input": [[1]], "output": [[1]]}],
                        "test": [{"input": [[1]], "output": [[1]]}],
                    }
                }
            )

    def test_duplicate_keys_and_extra_fields_fail(self) -> None:
        from arc_solver.io import parse_json_value

        with self.assertRaises(ArcValidationError):
            parse_json_value('{"00000001": 1, "00000001": 2}', path="sample")
        with self.assertRaises(ArcValidationError):
            tasks_from_document(
                {
                    "00000001": {
                        "train": [{"input": [[1]], "output": [[1]], "extra": 1}],
                        "test": [{"input": [[1]]}],
                    }
                }
            )

    def test_alignment(self) -> None:
        tasks = tasks_from_document(
            {
                "00000001": {
                    "train": [{"input": [[1]], "output": [[1]]}],
                    "test": [{"input": [[1]]}, {"input": [[2]]}],
                }
            }
        )
        solutions = solutions_from_document({"00000001": [[[1]], [[2]]]})
        align_tasks_and_solutions(tasks, solutions)
        with self.assertRaises(ArcValidationError):
            align_tasks_and_solutions(tasks, solutions_from_document({"00000001": [[[1]]]}))
        with self.assertRaises(ArcValidationError):
            align_tasks_and_solutions(
                tasks,
                solutions_from_document({"00000002": [[[1]], [[2]]]}),
            )


if __name__ == "__main__":
    unittest.main()
