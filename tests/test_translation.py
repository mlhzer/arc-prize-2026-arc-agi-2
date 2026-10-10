"""Synthetic tests for the preregistered bounded translation search."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from arc_solver.hypothesis import infer_exact_hypotheses
from arc_solver.translation import (
    TranslationHypothesis,
    apply_translation_hypothesis,
    infer_translation_hypotheses,
    modal_color,
    rank_translation_hypotheses,
    select_translation_attempts,
    translate,
)
from arc_solver.types import Task, TestInput, TrainPair


def g(*rows: tuple[int, ...]) -> tuple[tuple[int, ...], ...]:
    return tuple(rows)


def task(task_id: str, pairs: list[tuple[tuple, tuple]], tests: list[tuple]) -> Task:
    return Task(
        task_id=task_id,
        train=tuple(TrainPair(g(*left), g(*right)) for left, right in pairs),
        test=tuple(TestInput(g(*item)) for item in tests),
    )


class TranslationPrimitiveTests(unittest.TestCase):
    def test_modal_tie_uses_lowest_color(self) -> None:
        self.assertEqual(modal_color(g((2, 0), (1, 2))), 2)
        self.assertEqual(modal_color(g((1, 0), (2, 3))), 0)

    def test_positive_and_negative_axes(self) -> None:
        self.assertEqual(translate(g((1, 0), (0, 0)), 1, 0), g((0, 0), (1, 0)))
        self.assertEqual(translate(g((0, 0), (0, 1)), -1, 0), g((0, 1), (0, 0)))
        self.assertEqual(translate(g((1, 0, 0),), 0, 1), g((0, 1, 0),))
        self.assertEqual(translate(g((0, 0, 1),), 0, -1), g((0, 1, 0),))

    def test_rectangular_canvas_and_background_fill(self) -> None:
        shifted = translate(g((1, 0, 0), (0, 0, 0)), 0, 1)
        self.assertEqual(shifted, g((0, 1, 0), (0, 0, 0)))
        self.assertEqual(len(shifted), 2)
        self.assertEqual(len(shifted[0]), 3)

    def test_foreground_clip_rejected(self) -> None:
        self.assertIsNone(translate(g((1, 0), (0, 0)), -1, 0))


class InferenceTests(unittest.TestCase):
    def test_diagonal_shift_and_color_remap(self) -> None:
        sample = task(
            "00000031",
            [(((1, 0), (0, 0)), ((0, 0), (0, 7)))],
            [((1, 0), (0, 0))],
        )
        found = [item for item in infer_translation_hypotheses(sample) if item.geometry_id == "identity"]
        shift = next(item for item in found if (item.dy, item.dx) == (1, 1))
        self.assertEqual(shift.color_map, ((0, 0), (1, 7)))
        self.assertEqual(apply_translation_hypothesis(shift, g((1, 0), (0, 0))), g((0, 0), (0, 7)))
        self.assertEqual(
            [item for item in infer_exact_hypotheses(sample) if item.geometry_id == "identity"],
            [],
        )

    def test_inconsistent_shifts_rejected(self) -> None:
        sample = task(
            "00000032",
            [
                (((1, 0), (0, 0)), ((0, 0), (0, 1))),
                (((1, 0), (0, 0)), ((1, 0), (0, 0))),
            ],
            [((1, 0), (0, 0))],
        )
        identity = [
            item
            for item in infer_translation_hypotheses(sample)
            if item.geometry_id == "identity" and (item.dy, item.dx) != (0, 0)
        ]
        self.assertEqual(identity, [])

    def test_incompatible_dimensions_rejected(self) -> None:
        sample = task(
            "00000033",
            [(((1, 0),), ((0, 0), (0, 1)))],
            [((1, 0),)],
        )
        self.assertEqual(infer_translation_hypotheses(sample), ())

    def test_training_inputs_only(self) -> None:
        first = task("00000034", [(((1, 0), (0, 0)), ((0, 0), (0, 1)))], [((1, 0), (0, 0))])
        second = task("00000034", [(((1, 0), (0, 0)), ((0, 0), (0, 1)))], [((9, 9), (8, 8))])
        self.assertEqual(
            [item.hypothesis_id for item in infer_translation_hypotheses(first)],
            [item.hypothesis_id for item in infer_translation_hypotheses(second)],
        )

    def test_unseen_color_stays_identity(self) -> None:
        sample = task(
            "00000035",
            [(((1, 0), (0, 0)), ((0, 0), (0, 4)))],
            [((1, 9), (0, 0))],
        )
        shift = next(
            item
            for item in infer_translation_hypotheses(sample)
            if item.geometry_id == "identity" and (item.dy, item.dx) == (1, 1)
        )
        self.assertEqual(apply_translation_hypothesis(shift, g((9, 0), (0, 0))), g((0, 0), (0, 9)))


class RankingTests(unittest.TestCase):
    def test_zero_shift_precedes_nonzero_and_order_is_stable(self) -> None:
        def make(dy: int, dx: int, geometry: str, complexity: int, recolors: int) -> TranslationHypothesis:
            return TranslationHypothesis(
                schema_version=1,
                hypothesis_id=f"{geometry}:{dy}:{dx}",
                task_id="00000036",
                geometry_id=geometry,
                geometry_complexity=complexity,
                dy=dy,
                dx=dx,
                translation_complexity=abs(dy) + abs(dx),
                color_map=((1, 1),) if recolors == 0 else ((1, 2),),
                unseen_color_policy="identity",
                non_identity_assignment_count=recolors,
                demonstration_fit="exact",
                generator_version="phase2.bounded_translation_search.v2",
            )

        ranked = rank_translation_hypotheses(
            (
                make(1, 0, "identity", 0, 0),
                make(0, 0, "rotate_180", 3, 0),
                make(0, 1, "identity", 0, 0),
                make(-1, 0, "identity", 0, 0),
                make(0, 0, "identity", 0, 0),
            )
        )
        self.assertEqual(
            [(item.geometry_id, item.dy, item.dx) for item in ranked],
            [
                ("identity", 0, 0),
                ("identity", -1, 0),
                ("identity", 0, 1),
                ("identity", 1, 0),
                ("rotate_180", 0, 0),
            ],
        )
        again = rank_translation_hypotheses(tuple(reversed(ranked)))
        self.assertEqual(
            [item.hypothesis_id for item in ranked],
            [item.hypothesis_id for item in again],
        )

    def test_duplicate_grids_collapse_to_one_attempt_source(self) -> None:
        sample = task(
            "00000037",
            [(((1, 0), (0, 0)), ((0, 0), (0, 1)))],
            [((1, 0), (0, 0))],
        )
        ranked = rank_translation_hypotheses(infer_translation_hypotheses(sample))
        attempt_1, _attempt_2, sources, distinct, selection = select_translation_attempts(
            g((1, 0), (0, 0)), ranked
        )
        self.assertEqual(attempt_1, g((0, 0), (0, 1)))
        self.assertEqual(selection, "one_hypothesis_plus_fallback")
        self.assertEqual(distinct, 1)
        self.assertEqual(sources[1], "phase1:identity")
