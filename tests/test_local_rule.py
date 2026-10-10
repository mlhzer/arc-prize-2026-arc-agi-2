"""Synthetic tests for the repeated radius-1 local rule."""

from __future__ import annotations

import inspect
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from arc_solver.local_rule import (
    NEIGHBOURHOOD_OFFSETS,
    OUTSIDE,
    LocalRuleHypothesis,
    apply_local_rule,
    infer_local_rules,
    neighbourhood_signature,
    rank_local_rules,
    select_local_rule_attempts,
)
from arc_solver.transforms import geometry_ids
from arc_solver.types import Task, TestInput, TrainPair


def g(*rows: tuple[int, ...]) -> tuple[tuple[int, ...], ...]:
    return tuple(rows)


def task(task_id: str, pairs: list[tuple[tuple, tuple]], tests: list[tuple]) -> Task:
    return Task(
        task_id=task_id,
        train=tuple(TrainPair(g(*left), g(*right)) for left, right in pairs),
        test=tuple(TestInput(g(*item)) for item in tests),
    )


class SignatureTests(unittest.TestCase):
    def test_corner_edge_and_interior_signatures(self) -> None:
        grid = g((1, 2, 3), (4, 5, 6), (7, 8, 9))
        corner = neighbourhood_signature(grid, 0, 0)
        self.assertEqual(corner[4], 1)
        self.assertEqual(corner[0], OUTSIDE)
        self.assertEqual(corner[5], 2)
        self.assertEqual(corner[7], 4)
        edge = neighbourhood_signature(grid, 0, 1)
        self.assertEqual(edge[1], OUTSIDE)
        self.assertEqual(edge[4], 2)
        self.assertEqual(edge[3], 1)
        self.assertEqual(edge[5], 3)
        interior = neighbourhood_signature(grid, 1, 1)
        self.assertEqual(interior, (1, 2, 3, 4, 5, 6, 7, 8, 9))
        self.assertEqual(len(NEIGHBOURHOOD_OFFSETS), 9)
        self.assertNotIn(OUTSIDE, range(10))

    def test_all_eight_geometries_and_dimension_rejection(self) -> None:
        self.assertEqual(len(geometry_ids()), 8)
        sample = task("00000081", [(((1, 2, 3),), ((4, 5), (6, 7)))], [((1, 2, 3),)])
        result = infer_local_rules(sample)
        self.assertEqual(result.dimension_rejected, 8)
        self.assertEqual(result.hypotheses, ())
        self.assertEqual(result.rule_rejected, 0)


class RuleTests(unittest.TestCase):
    def test_recurring_consistent_change_is_learned(self) -> None:
        sample = task(
            "00000082",
            [
                (((0, 0, 0), (0, 1, 0), (0, 0, 0)), ((0, 0, 0), (0, 2, 0), (0, 0, 0))),
                (((0, 0, 0), (0, 1, 0), (0, 0, 0)), ((0, 0, 0), (0, 2, 0), (0, 0, 0))),
            ],
            [((0, 0, 0), (0, 1, 0), (0, 0, 0))],
        )
        result = infer_local_rules(sample)
        identity = next(item for item in result.hypotheses if item.geometry_id == "identity")
        self.assertEqual(identity.rule_count, 1)
        self.assertEqual(
            apply_local_rule(identity, g((0, 0, 0), (0, 1, 0), (0, 0, 0))),
            g((0, 0, 0), (0, 2, 0), (0, 0, 0)),
        )

    def test_recurring_conflict_is_rejected(self) -> None:
        sample = task(
            "00000083",
            [
                (((0, 0, 0), (0, 1, 0), (0, 0, 0)), ((0, 0, 0), (0, 2, 0), (0, 0, 0))),
                (((0, 0, 0), (0, 1, 0), (0, 0, 0)), ((0, 0, 0), (0, 3, 0), (0, 0, 0))),
            ],
            [((0, 0, 0), (0, 1, 0), (0, 0, 0))],
        )
        self.assertFalse(any(item.geometry_id == "identity" for item in infer_local_rules(sample).hypotheses))

    def test_singleton_identity_allowed_and_singleton_change_rejected(self) -> None:
        kept = task(
            "00000084",
            [(((0, 0, 0), (0, 1, 0), (0, 0, 0)), ((0, 0, 0), (0, 1, 0), (0, 0, 0)))],
            [((0, 0, 0), (0, 9, 0), (0, 0, 0))],
        )
        identity = next(item for item in infer_local_rules(kept).hypotheses if item.geometry_id == "identity")
        self.assertEqual(identity.rule_count, 0)
        self.assertEqual(
            apply_local_rule(identity, g((0, 0, 0), (0, 9, 0), (0, 0, 0))),
            g((0, 0, 0), (0, 9, 0), (0, 0, 0)),
        )
        changed = task(
            "00000085",
            [(((0, 0, 0), (0, 1, 0), (0, 0, 0)), ((0, 0, 0), (0, 2, 0), (0, 0, 0)))],
            [((0, 0, 0), (0, 1, 0), (0, 0, 0))],
        )
        self.assertFalse(any(item.geometry_id == "identity" for item in infer_local_rules(changed).hypotheses))

    def test_ranking_dedup_and_no_solution_load(self) -> None:
        def make(rules, geometry="identity", complexity=0):
            return LocalRuleHypothesis(
                schema_version=1,
                hypothesis_id=geometry + str(len(rules)),
                task_id="00000086",
                geometry_id=geometry,
                geometry_complexity=complexity,
                rules=rules,
                rule_count=len(rules),
                demonstration_fit="exact",
                generator_version="phase2.repeated_local_rule_search.v5",
            )

        signature = (OUTSIDE,) * 9
        ranked = rank_local_rules(
            (
                make(((signature, 2),), "rotate_180", 3),
                make(((signature, 2), (signature[:-1] + (1,), 3))),
                make(()),
            )
        )
        self.assertEqual(ranked[0].rule_count, 0)
        sample = task(
            "00000087",
            [
                (((0, 0, 0), (0, 1, 0), (0, 0, 0)), ((0, 0, 0), (0, 2, 0), (0, 0, 0))),
                (((0, 0, 0), (0, 1, 0), (0, 0, 0)), ((0, 0, 0), (0, 2, 0), (0, 0, 0))),
            ],
            [((4, 5, 6), (7, 1, 8), (9, 3, 2))],
        )
        again = task(
            "00000087",
            [
                (((0, 0, 0), (0, 1, 0), (0, 0, 0)), ((0, 0, 0), (0, 2, 0), (0, 0, 0))),
                (((0, 0, 0), (0, 1, 0), (0, 0, 0)), ((0, 0, 0), (0, 2, 0), (0, 0, 0))),
            ],
            [((1, 1, 1),)],
        )
        self.assertEqual(
            [item.hypothesis_id for item in infer_local_rules(sample).hypotheses],
            [item.hypothesis_id for item in infer_local_rules(again).hypotheses],
        )
        _one, _two, sources, distinct, selection = select_local_rule_attempts(
            g((0, 0, 0), (0, 1, 0), (0, 0, 0)),
            infer_local_rules(sample).hypotheses,
        )
        self.assertEqual(selection, "one_hypothesis_plus_fallback")
        self.assertEqual(distinct, 1)
        self.assertEqual(sources[1], "phase1:identity")
        self.assertNotIn("solutions", inspect.getsource(infer_local_rules))
        self.assertNotIn("task.test", inspect.getsource(infer_local_rules))
