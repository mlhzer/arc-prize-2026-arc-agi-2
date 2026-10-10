"""Synthetic tests for colour-specific shift search."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from arc_solver.color_shift import (
    ColorShiftHypothesis,
    apply_color_shift,
    rank_color_shift_hypotheses,
    search_color_shifts,
    select_color_shift_attempts,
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


def identity_shifts(result):
    return [
        item
        for item in result.hypotheses
        if item.geometry_id == "identity"
    ]


class ShiftTests(unittest.TestCase):
    def test_positive_and_negative_axes(self) -> None:
        right = task("00000041", [(((1, 0, 0),), ((0, 1, 0),))], [((1, 0, 0),)])
        found = identity_shifts(search_color_shifts(right))
        self.assertTrue(any(item.shifts == ((1, 0, 1),) for item in found))
        left = task("00000042", [(((0, 0, 1),), ((0, 1, 0),))], [((0, 0, 1),)])
        self.assertTrue(any(item.shifts == ((1, 0, -1),) for item in identity_shifts(search_color_shifts(left))))
        down = task("00000043", [(((1, 0), (0, 0)), ((0, 0), (1, 0)))], [((1, 0), (0, 0))])
        self.assertTrue(any(item.shifts == ((1, 1, 0),) for item in identity_shifts(search_color_shifts(down))))
        up = task("00000044", [(((0, 0), (1, 0)), ((1, 0), (0, 0)))], [((0, 0), (1, 0))])
        self.assertTrue(any(item.shifts == ((1, -1, 0),) for item in identity_shifts(search_color_shifts(up))))

    def test_shared_displacement_across_demonstrations(self) -> None:
        sample = task(
            "00000045",
            [
                (((1, 0, 0),), ((0, 1, 0),)),
                (((1, 0, 0),), ((0, 1, 0),)),
            ],
            [((1, 0, 0),)],
        )
        shifts = [item.shifts for item in identity_shifts(search_color_shifts(sample))]
        self.assertIn(((1, 0, 1),), shifts)

    def test_different_colours_move_independently(self) -> None:
        sample = task(
            "00000046",
            [(((1, 2, 0), (0, 0, 0), (0, 0, 0)), ((0, 1, 0), (0, 0, 0), (2, 0, 0)))],
            [((1, 2, 0), (0, 0, 0), (0, 0, 0))],
        )
        found = identity_shifts(search_color_shifts(sample))
        self.assertTrue(any(item.shifts == ((1, 0, 1), (2, 2, -1)) for item in found))

    def test_clip_and_collision_do_not_fit(self) -> None:
        clipped = task(
            "00000047",
            [(((1, 0, 1), (0, 0, 0), (0, 0, 0)), ((0, 1, 0), (0, 0, 0), (0, 0, 0)))],
            [((1, 0, 1), (0, 0, 0), (0, 0, 0))],
        )
        self.assertEqual(identity_shifts(search_color_shifts(clipped)), [])
        colliding = task(
            "00000048",
            [(((1, 2), (0, 0)), ((0, 0), (5, 0)))],
            [((1, 2), (0, 0))],
        )
        # Colour 1 must move down and colour 2 must move down onto the same cell.
        self.assertFalse(any(item.shifts == ((1, 1, 0), (2, 1, -1)) for item in identity_shifts(search_color_shifts(colliding))))

    def test_rectangular_and_incompatible_dimensions(self) -> None:
        rectangular = task(
            "00000049",
            [(((1, 0, 0), (0, 0, 0)), ((0, 1, 0), (0, 0, 0)))],
            [((1, 0, 0), (0, 0, 0))],
        )
        self.assertTrue(identity_shifts(search_color_shifts(rectangular)))
        incompatible = task("00000050", [(((1, 0),), ((0, 0), (1, 0)))], [((1, 0),)])
        self.assertEqual(search_color_shifts(incompatible).hypotheses, ())

    def test_many_to_one_colour_map(self) -> None:
        sample = task(
            "00000051",
            [(((1, 2, 0),), ((5, 5, 0),))],
            [((1, 2, 0),)],
        )
        found = identity_shifts(search_color_shifts(sample))
        zero = next(item for item in found if item.shifts == ((1, 0, 0), (2, 0, 0)))
        self.assertEqual(zero.color_map, ((0, 0), (1, 5), (2, 5)))

    def test_background_in_one_demonstration_and_foreground_in_another(self) -> None:
        sample = task(
            "00000052",
            [
                (((1, 1), (1, 1)), ((7, 7), (7, 7))),
                (((2, 0), (0, 0)), ((0, 0), (5, 0))),
            ],
            [((2, 0), (0, 0))],
        )
        found = identity_shifts(search_color_shifts(sample))
        self.assertTrue(any((2, 1, 0) in item.shifts and (1, 0, 0) not in item.shifts for item in found))

    def test_all_background_and_modal_tie(self) -> None:
        solid = task("00000053", [(((1, 1), (1, 1)), ((4, 4), (4, 4)))], [((1, 1), (1, 1))])
        result = search_color_shifts(solid)
        self.assertFalse(result.budget_exhausted)
        self.assertTrue(any(item.shifts == () and (1, 4) in item.color_map for item in result.hypotheses))
        mixed = task("00000054", [(((2, 0), (1, 3)), ((2, 0), (1, 3)))], [((2, 0), (1, 3))])
        self.assertTrue(search_color_shifts(mixed).hypotheses)

    def test_unseen_colour_defaults_to_zero_shift_and_identity(self) -> None:
        sample = task("00000055", [(((1, 0, 0),), ((0, 1, 0),))], [((9, 0, 0),)])
        shift = next(item for item in identity_shifts(search_color_shifts(sample)) if (1, 0, 1) in item.shifts)
        self.assertEqual(apply_color_shift(shift, g((9, 0, 0),)), g((9, 0, 0),))

    def test_test_input_does_not_change_hypotheses(self) -> None:
        first = task("00000056", [(((1, 0, 0),), ((0, 1, 0),))], [((1, 0, 0),)])
        second = task("00000056", [(((1, 0, 0),), ((0, 1, 0),))], [((4, 5, 6),)])
        self.assertEqual(
            [item.hypothesis_id for item in search_color_shifts(first).hypotheses],
            [item.hypothesis_id for item in search_color_shifts(second).hypotheses],
        )

    def test_ranking_and_duplicate_grids(self) -> None:
        def make(shifts, geometry="identity", complexity=0, recolors=0):
            return ColorShiftHypothesis(
                schema_version=1,
                hypothesis_id=str(shifts),
                task_id="00000057",
                geometry_id=geometry,
                geometry_complexity=complexity,
                shifts=shifts,
                translation_complexity=sum(abs(dy) + abs(dx) for _color, dy, dx in shifts),
                color_map=((1, 1),) if recolors == 0 else ((1, 2),),
                unseen_color_policy="identity",
                non_identity_assignment_count=recolors,
                demonstration_fit="exact",
                generator_version="phase2.color_specific_shift_search.v3",
            )

        ranked = rank_color_shift_hypotheses(
            (
                make(((1, 1, 0),)),
                make(((1, 0, 0),), geometry="rotate_180", complexity=3),
                make(((1, 0, 0),)),
                make(((2, 0, 1), (1, 0, 0),)),
            )
        )
        self.assertEqual(ranked[0].hypothesis_id, str(((1, 0, 0),)))
        sample = task("00000058", [(((1, 0, 0),), ((0, 1, 0),))], [((1, 0, 0),)])
        result = search_color_shifts(sample)
        _one, _two, sources, distinct, selection = select_color_shift_attempts(g((1, 0, 0),), result.hypotheses)
        self.assertEqual(selection, "one_hypothesis_plus_fallback")
        self.assertEqual(distinct, 1)
        self.assertEqual(sources[1], "phase1:identity")

    def test_budget_exhaustion_is_not_a_completed_empty_search(self) -> None:
        sample = task(
            "00000059",
            [(((1, 2, 0), (3, 0, 0), (0, 0, 0)), ((1, 2, 0), (3, 0, 0), (0, 0, 0)))],
            [((1, 2, 0), (3, 0, 0), (0, 0, 0))],
        )
        limited = search_color_shifts(sample, max_nodes=2)
        complete = search_color_shifts(sample, max_nodes=10_000)
        self.assertTrue(limited.budget_exhausted)
        self.assertEqual(limited.nodes, 2)
        self.assertFalse(complete.budget_exhausted)
        self.assertGreater(complete.nodes, 2)
        self.assertTrue(complete.hypotheses)
