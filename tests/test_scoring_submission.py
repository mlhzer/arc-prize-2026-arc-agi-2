"""Synthetic scoring and submission tests."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from arc_solver.scoring import LabeledAttempt, score_labeled_attempts
from arc_solver.submission import (
    build_submission,
    serialize_submission,
    submission_from_bytes,
    validate_submission,
)
from arc_solver.types import ArcValidationError, Task, TestInput, TrainPair, validate_grid


def g(*rows: tuple[int, ...]) -> tuple[tuple[int, ...], ...]:
    return tuple(rows)


def task(task_id: str, tests: list[tuple[tuple[int, ...], ...]]) -> Task:
    return Task(
        task_id=task_id,
        train=(TrainPair(g((1,)), g((1,))),),
        test=tuple(TestInput(item) for item in tests),
    )


def row(task_id: str, index: int, attempt_1, attempt_2, solution) -> LabeledAttempt:
    return LabeledAttempt(task_id, index, attempt_1, attempt_2, solution)


class ScoringTests(unittest.TestCase):
    def test_attempt_outcomes(self) -> None:
        solution = g((1, 2))
        other = g((9, 9))
        cases = [
            (solution, other, "1/1"),
            (other, solution, "1/1"),
            (solution, solution, "1/1"),
            (other, g((8, 8)), "0/1"),
        ]
        for attempt_1, attempt_2, ratio in cases:
            with self.subTest(ratio=ratio):
                report = score_labeled_attempts(
                    [row("00000001", 0, attempt_1, attempt_2, solution)]
                )
                self.assertEqual(report.score_ratio, ratio)
                self.assertEqual(report.denominator, 1)

    def test_multi_test_and_multiple_tasks(self) -> None:
        report = score_labeled_attempts(
            [
                row("00000001", 0, g((1,)), g((2,)), g((2,))),
                row("00000001", 1, g((3,)), g((4,)), g((5,))),
                row("00000002", 0, g((6,)), g((6,)), g((6,))),
            ]
        )
        self.assertEqual((report.numerator, report.denominator, report.score_ratio), (2, 3, "2/3"))
        self.assertEqual(report.whole_task_numerator, 1)
        self.assertEqual(report.whole_task_denominator, 2)

    def test_output_order_is_enforced(self) -> None:
        with self.assertRaises(ArcValidationError):
            score_labeled_attempts(
                [
                    row("00000001", 1, g((1,)), g((1,)), g((1,))),
                    row("00000001", 0, g((1,)), g((1,)), g((1,))),
                ]
            )
        with self.assertRaises(ArcValidationError):
            score_labeled_attempts(
                [
                    row("00000001", 0, g((1,)), g((1,)), g((1,))),
                    row("00000002", 0, g((1,)), g((1,)), g((1,))),
                    row("00000001", 1, g((1,)), g((1,)), g((1,))),
                ]
            )

    def test_zero_denominator_is_rejected(self) -> None:
        with self.assertRaises(ArcValidationError):
            score_labeled_attempts([])


class SubmissionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tasks = [
            task("00000002", [g((1, 2))]),
            task("00000001", [g((3,)), g((4, 5))]),
        ]
        self.attempts = {
            ("00000002", 0): (g((1, 2)), g((2, 1))),
            ("00000001", 0): (g((3,)), g((3,))),
            ("00000001", 1): (g((4, 5)), g((5, 4))),
        }

    def test_deterministic_round_trip(self) -> None:
        document = build_submission(self.tasks, self.attempts)
        first = serialize_submission(document)
        second = serialize_submission(document)
        self.assertEqual(first, second)
        parsed = submission_from_bytes(first)
        validate_submission(parsed, self.tasks)
        self.assertEqual(list(parsed), ["00000002", "00000001"])
        self.assertEqual(list(parsed["00000002"][0]), ["attempt_1", "attempt_2"])

    def test_rejections(self) -> None:
        document = build_submission(self.tasks, self.attempts)
        missing = dict(document)
        del missing["00000001"]
        extra = dict(document)
        extra["00000003"] = document["00000002"]
        reordered = {"00000001": document["00000001"], "00000002": document["00000002"]}
        short = {
            "00000002": document["00000002"],
            "00000001": document["00000001"][:1],
        }
        bad_fields = {
            "00000002": [{"attempt_1": [[1, 2]], "attempt_2": [[2, 1]], "extra": [[1]]}],
            "00000001": document["00000001"],
        }
        bad_grid = {
            "00000002": [{"attempt_1": [[True]], "attempt_2": [[1, 2]]}],
            "00000001": document["00000001"],
        }
        cases = [missing, extra, reordered, short, bad_fields, bad_grid]
        for case in cases:
            with self.subTest(case=sorted(case)):
                with self.assertRaises(ArcValidationError):
                    validate_submission(case, self.tasks)

    def test_malformed_attempt_grid_fails_before_write(self) -> None:
        attempts = dict(self.attempts)
        attempts["00000002", 0] = ([[10]], g((1, 2)))
        with self.assertRaises(ArcValidationError):
            build_submission(self.tasks, attempts)
        validate_grid([[1, 2]])


if __name__ == "__main__":
    unittest.main()
