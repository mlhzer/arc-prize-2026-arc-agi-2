"""Synthetic tests for singleton-restricted colour shifts."""

from __future__ import annotations

import inspect
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from arc_solver.color_singleton import (
    SingletonShiftHypothesis,
    apply_singleton_shift,
    eligible_colour_count,
    rank_singleton_hypotheses,
    search_singleton_shifts,
    select_singleton_attempts,
)
from arc_solver.translation import modal_color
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
    return [item for item in result.hypotheses if item.geometry_id == "identity"]


class SingletonRuleTests(unittest.TestCase):
    def test_singleton_moves_across_demonstrations(self) -> None:
        sample = task(
            "00000061",
            [
                (((1, 0, 0),), ((0, 1, 0),)),
                (((1, 0, 0),), ((0, 1, 0),)),
            ],
            [((1, 0, 0),)],
        )
        result = search_singleton_shifts(sample)
        self.assertEqual(result.search_status, "complete_fit")
        self.assertEqual(eligible_colour_count(sample), 1)
        self.assertTrue(any(item.shifts == ((1, 0, 1),) for item in identity_shifts(result)))

    def test_multi_cell_colour_is_ineligible_for_the_task(self) -> None:
        sample = task(
            "00000062",
            [
                (((1, 1, 0), (2, 0, 0)), ((1, 1, 0), (0, 0, 0))),
                (((1, 0, 0),), ((0, 1, 0),)),
            ],
            [((1, 0, 0),)],
        )
        self.assertEqual(eligible_colour_count(sample), 1)
        found = identity_shifts(search_singleton_shifts(sample))
        self.assertFalse(any(any(color == 1 and (dy, dx) != (0, 0) for color, dy, dx in item.shifts) for item in found))

    def test_background_in_one_demo_and_singleton_in_another(self) -> None:
        sample = task(
            "00000063",
            [
                (((1, 1), (1, 1)), ((7, 7), (7, 7))),
                (((2, 0), (0, 0)), ((0, 0), (5, 0))),
            ],
            [((2, 0), (0, 0))],
        )
        found = identity_shifts(search_singleton_shifts(sample))
        self.assertTrue(any((2, 1, 0) in item.shifts for item in found))

    def test_modal_tie_uses_lowest_colour(self) -> None:
        grid = g((1, 2), (2, 1))
        self.assertEqual(modal_color(grid), 1)

    def test_zero_eligible_colours_still_checks_recolour(self) -> None:
        solid = task("00000064", [(((3, 3), (3, 3)), ((4, 4), (4, 4)))], [((3, 3), (3, 3))])
        result = search_singleton_shifts(solid)
        self.assertEqual(result.eligible_colour_count, 0)
        self.assertEqual(result.search_status, "complete_fit")
        self.assertEqual(result.nodes, 0)
        self.assertTrue(any(item.shifts == () for item in result.hypotheses))
        blocked = task(
            "00000065",
            [(((1, 1, 0), (0, 0, 0)), ((0, 0, 0), (1, 1, 0)))],
            [((1, 1, 0), (0, 0, 0))],
        )
        self.assertEqual(eligible_colour_count(blocked), 0)
        self.assertEqual(identity_shifts(search_singleton_shifts(blocked)), [])

    def test_clip_collision_and_shape(self) -> None:
        clipped = task(
            "00000066",
            [(((1, 0, 1), (0, 0, 0), (0, 0, 0)), ((0, 1, 0), (0, 0, 0), (0, 0, 0)))],
            [((1, 0, 1), (0, 0, 0), (0, 0, 0))],
        )
        self.assertEqual(identity_shifts(search_singleton_shifts(clipped)), [])
        incompatible = task("00000067", [(((1, 0),), ((0, 0), (1, 0)))], [((1, 0),)])
        self.assertEqual(search_singleton_shifts(incompatible).search_status, "complete_no_fit")

    def test_global_colour_map_and_unseen_colour(self) -> None:
        mapped = task("00000068", [(((1, 0, 0),), ((0, 6, 0),))], [((9, 0, 0),)])
        shift = next(item for item in identity_shifts(search_singleton_shifts(mapped)) if (1, 0, 1) in item.shifts)
        self.assertIn((1, 6), shift.color_map)
        self.assertEqual(apply_singleton_shift(shift, g((9, 0, 0),)), g((9, 0, 0),))

    def test_ranking_and_duplicate_predictions(self) -> None:
        def make(shifts, geometry="identity", complexity=0):
            return SingletonShiftHypothesis(
                schema_version=1,
                hypothesis_id=str(shifts) + geometry,
                task_id="00000069",
                geometry_id=geometry,
                geometry_complexity=complexity,
                shifts=shifts,
                translation_complexity=sum(abs(dy) + abs(dx) for _color, dy, dx in shifts),
                color_map=((1, 1),),
                unseen_color_policy="identity",
                non_identity_assignment_count=0,
                demonstration_fit="exact",
                generator_version="phase2.color_singleton_shift_search.v4",
            )

        ranked = rank_singleton_hypotheses(
            (make(((1, 1, 0),)), make(((1, 0, 0),), "rotate_180", 3), make(((1, 0, 0),)))
        )
        self.assertEqual(ranked[0].shifts, ((1, 0, 0),))
        sample = task("00000070", [(((1, 0, 0),), ((0, 1, 0),))], [((1, 0, 0),)])
        result = search_singleton_shifts(sample)
        _one, _two, sources, distinct, selection = select_singleton_attempts(g((1, 0, 0),), result.hypotheses)
        self.assertEqual(selection, "one_hypothesis_plus_fallback")
        self.assertEqual(distinct, 1)
        self.assertEqual(sources[1], "phase1:identity")

    def test_budget_status_is_distinct_from_complete_no_fit(self) -> None:
        sample = task(
            "00000071",
            [(((1, 2, 0), (3, 0, 0), (0, 0, 0)), ((1, 2, 0), (3, 0, 0), (0, 0, 0)))],
            [((1, 2, 0), (3, 0, 0), (0, 0, 0))],
        )
        limited = search_singleton_shifts(sample, max_nodes=3)
        complete = search_singleton_shifts(sample, max_nodes=10_000)
        self.assertEqual(limited.search_status, "budget_exhausted_with_hypothesis")
        self.assertEqual(limited.nodes, 3)
        self.assertEqual(complete.search_status, "complete_fit")
        self.assertGreater(complete.nodes, 2)
        empty = task("00000072", [(((1, 0),), ((0, 0), (1, 0)))], [((1, 0),)])
        self.assertEqual(search_singleton_shifts(empty).search_status, "complete_no_fit")

    def test_inference_source_does_not_load_solution_files(self) -> None:
        source = inspect.getsource(search_singleton_shifts)
        self.assertNotIn("solutions", source)
        self.assertNotIn("task.test", source)
