"""Synthetic tests for Phase-2 transforms, color maps, ranking, and splits."""

from __future__ import annotations

import inspect
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from arc_solver.baseline import BaselineSettings, generate_task, identity_grid, rotate_180
from arc_solver.hypothesis import (
    apply_color_map,
    apply_hypothesis,
    infer_color_map,
    infer_exact_hypotheses,
    rank_hypotheses,
)
from arc_solver.phase2 import compare_on_tasks, search_task, select_attempts
from arc_solver.phase2_split import (
    FORBIDDEN_DECISION_OR_SEALED_IDS,
    allocate_training_ids,
    allocation_counts,
    split_sort_key,
)
from arc_solver.transforms import GEOMETRY_COMPLEXITY, TRANSFORMS, apply_geometry
from arc_solver.types import Task, TaskSolutions, TestInput, TrainPair


ROOT = Path(__file__).resolve().parents[1]
RECT = ((1, 2, 3), (4, 5, 6))
SQUARE = ((1, 2), (3, 4))


def g(*rows: tuple[int, ...]) -> tuple[tuple[int, ...], ...]:
    return tuple(rows)


def task(task_id: str, pairs: list[tuple[tuple, tuple]], tests: list[tuple]) -> Task:
    return Task(
        task_id=task_id,
        train=tuple(TrainPair(g(*left), g(*right)) for left, right in pairs),
        test=tuple(TestInput(g(*item)) for item in tests),
    )


class TransformTests(unittest.TestCase):
    def test_rectangle_and_square_geometry(self) -> None:
        expected = {
            "identity": RECT,
            "reflect_horizontal": ((3, 2, 1), (6, 5, 4)),
            "reflect_vertical": ((4, 5, 6), (1, 2, 3)),
            "rotate_180": ((6, 5, 4), (3, 2, 1)),
            "rotate_90": ((4, 1), (5, 2), (6, 3)),
            "rotate_270": ((3, 6), (2, 5), (1, 4)),
            "reflect_main_diagonal": ((1, 4), (2, 5), (3, 6)),
            "reflect_anti_diagonal": ((6, 3), (5, 2), (4, 1)),
        }
        square = {
            "identity": SQUARE,
            "reflect_horizontal": ((2, 1), (4, 3)),
            "reflect_vertical": ((3, 4), (1, 2)),
            "rotate_180": ((4, 3), (2, 1)),
            "rotate_90": ((3, 1), (4, 2)),
            "rotate_270": ((2, 4), (1, 3)),
            "reflect_main_diagonal": ((1, 3), (2, 4)),
            "reflect_anti_diagonal": ((4, 2), (3, 1)),
        }
        self.assertEqual(len(TRANSFORMS), 8)
        for name, _rank in GEOMETRY_COMPLEXITY:
            self.assertEqual(apply_geometry(name, RECT), expected[name])
            self.assertEqual(apply_geometry(name, SQUARE), square[name])
            self.assertEqual(len(expected[name]), len(expected[name][0]) and len(expected[name]))
        self.assertEqual(len(expected["rotate_90"]), 3)
        self.assertEqual(len(expected["rotate_90"][0]), 2)
        self.assertEqual(len(expected["reflect_main_diagonal"]), 3)
        self.assertEqual(apply_geometry("rotate_180", RECT), rotate_180(RECT))
        self.assertEqual(apply_geometry("identity", RECT), identity_grid(RECT))

    def test_transforms_are_deterministic_and_do_not_mutate(self) -> None:
        raw = [[1, 2, 3], [4, 5, 6]]
        snapshot = [[1, 2, 3], [4, 5, 6]]
        grid = g((1, 2, 3), (4, 5, 6))
        for name in TRANSFORMS:
            self.assertEqual(apply_geometry(name, grid), apply_geometry(name, grid))
        self.assertEqual(grid, g((1, 2, 3), (4, 5, 6)))
        self.assertEqual(raw, snapshot)


class ColorMapTests(unittest.TestCase):
    def test_consistent_many_to_one_and_contradiction(self) -> None:
        transformed = (g((1, 1), (2, 3)),)
        outputs = (g((4, 4), (4, 5)),)
        mapping = infer_color_map(transformed, outputs)
        self.assertEqual(mapping, ((1, 4), (2, 4), (3, 5)))
        self.assertIsNone(
            infer_color_map((g((1, 1),),), (g((2, 3),),))
        )

    def test_dimension_mismatch_rejects_geometry(self) -> None:
        sample = task(
            "00000010",
            [(((1, 2),), ((3, 4), (5, 6)))],
            [((1, 2),)],
        )
        self.assertEqual(infer_exact_hypotheses(sample), ())

    def test_exact_fit_and_unseen_color_identity(self) -> None:
        sample = task(
            "00000011",
            [(((1, 2), (2, 1)), ((7, 2), (2, 7)))],
            [((1, 9),)],
        )
        found = infer_exact_hypotheses(sample)
        identity = next(item for item in found if item.geometry_id == "identity")
        self.assertEqual(identity.color_map, ((1, 7), (2, 2)))
        self.assertEqual(identity.non_identity_assignment_count, 1)
        self.assertEqual(apply_hypothesis(identity, g((1, 9))), g((7, 9)))
        self.assertEqual(identity.hypothesis_id, infer_exact_hypotheses(sample)[0].hypothesis_id or identity.hypothesis_id)
        again = infer_exact_hypotheses(sample)
        self.assertEqual(
            [item.hypothesis_id for item in found],
            [item.hypothesis_id for item in again],
        )

    def test_ranking_prefers_fewer_recolors_then_geometry(self) -> None:
        sample = task(
            "00000012",
            [(((1, 2), (2, 1)), ((1, 2), (2, 1)))],
            [((1, 2), (3, 4))],
        )
        ranked = rank_hypotheses(infer_exact_hypotheses(sample))
        self.assertEqual(ranked[0].geometry_id, "identity")
        self.assertLessEqual(ranked[0].non_identity_assignment_count, ranked[-1].non_identity_assignment_count)
        self.assertEqual(
            [item.hypothesis_id for item in ranked],
            [item.hypothesis_id for item in rank_hypotheses(tuple(reversed(ranked)))],
        )


class SelectionTests(unittest.TestCase):
    def test_zero_one_and_two_candidate_behavior(self) -> None:
        none = task(
            "00000020",
            [(((1, 2),), ((3, 4), (5, 6)))],
            [((1, 2),)],
        )
        searched = search_task(none)
        self.assertEqual(searched.attempts[0].selection, "baseline_fallback")
        self.assertEqual(searched.attempts[0].attempt_1, g((1, 2)))
        self.assertEqual(searched.attempts[0].attempt_2, g((2, 1)))
        baseline = generate_task(
            none,
            BaselineSettings("c", "phase1.baseline.identity_rotate180.v1", 0, 0, (("attempts", 2),), ()),
        )
        self.assertEqual(searched.attempts[0].attempt_1, baseline[0].prediction_1.grid)
        self.assertEqual(searched.attempts[0].attempt_2, baseline[0].prediction_2.grid)

        one = task("00000021", [(((1,),), ((2,),))], [((1,),)])
        selected = search_task(one).attempts[0]
        self.assertEqual(selected.selection, "one_hypothesis_plus_fallback")
        self.assertEqual(selected.attempt_1, g((2,)))
        self.assertEqual(selected.attempt_2, g((1,)))

        two = task(
            "00000022",
            [(((1, 2), (2, 1)), ((1, 2), (2, 1)))],
            [((1, 2), (3, 4))],
        )
        chosen = search_task(two).attempts[0]
        self.assertEqual(chosen.selection, "two_hypotheses")
        self.assertEqual(chosen.attempt_1, g((1, 2), (3, 4)))
        self.assertEqual(chosen.attempt_2, rotate_180(g((1, 2), (3, 4))))
        self.assertNotEqual(chosen.attempt_1, chosen.attempt_2)

    def test_generation_api_has_no_solution_parameter(self) -> None:
        self.assertNotIn("solution", inspect.signature(search_task).parameters)
        self.assertNotIn("solutions", inspect.signature(infer_exact_hypotheses).parameters)
        with self.assertRaises(Exception):
            search_task(TaskSolutions("00000001", (g((1,),),)))  # type: ignore[arg-type]

    def test_same_split_comparison_and_dedup(self) -> None:
        sample = task(
            "00000023",
            [(((1,),), ((1,),))],
            [((1,),), ((2,),)],
        )
        settings = BaselineSettings("c", "phase1.baseline.identity_rotate180.v1", 0, 0, (), ())
        solutions = TaskSolutions("00000023", (g((1,),), g((9,),)))
        first = compare_on_tasks([sample], [solutions], settings)
        second = compare_on_tasks([sample], [solutions], settings)
        self.assertEqual(first.baseline.score.denominator, first.intervention.score.denominator)
        self.assertEqual(first.delta, second.delta)
        self.assertEqual(first.baseline.score.numerator, 1)
        grids = select_attempts(g((1,)), rank_hypotheses(infer_exact_hypotheses(sample)))
        self.assertEqual(grids[0], grids[1])


class ConfigFileTests(unittest.TestCase):
    def test_frozen_config_matches_training_ids_when_data_is_present(self) -> None:
        config_path = ROOT / "configs" / "phase2-experiment.json"
        data = ROOT / "Data" / "arc-prize-2026-arc-agi-2-data" / "arc-agi_training_challenges.json"
        if not config_path.is_file() or not data.is_file():
            self.skipTest("frozen config or official training file is absent")
        from arc_solver.io import load_challenge_file
        from arc_solver.phase2_run import validate_phase2_config
        import json

        config = json.loads(config_path.read_text(encoding="utf-8"))
        tasks = load_challenge_file(data)
        validate_phase2_config(config, tasks)
        decision = set(config["decision"]["task_ids"])
        sealed = set(config["sealed"]["task_ids"])
        self.assertTrue(decision.isdisjoint(sealed))
        self.assertTrue(decision.isdisjoint(FORBIDDEN_DECISION_OR_SEALED_IDS))
        self.assertTrue(sealed.isdisjoint(FORBIDDEN_DECISION_OR_SEALED_IDS))


class SplitTests(unittest.TestCase):
    def test_largest_remainder_and_exposure_barrier(self) -> None:
        self.assertEqual(allocation_counts(10), (7, 2, 1))
        self.assertEqual(allocation_counts(100), (70, 15, 15))
        ids = [f"{index:08x}" for index in range(20)]
        ids.append("00576224")
        ids.append("007bbfb7")
        ids.sort()
        allocation = allocate_training_ids(ids)
        self.assertEqual(
            allocation.development_count + allocation.decision_count + allocation.sealed_count,
            len(ids),
        )
        self.assertNotIn("00576224", allocation.decision_ids)
        self.assertNotIn("00576224", allocation.sealed_ids)
        self.assertIn("00576224", allocation.exposed_development_ids)
        self.assertTrue(set(allocation.decision_ids).isdisjoint(FORBIDDEN_DECISION_OR_SEALED_IDS))
        self.assertTrue(set(allocation.sealed_ids).isdisjoint(FORBIDDEN_DECISION_OR_SEALED_IDS))
        again = allocate_training_ids(ids)
        self.assertEqual(allocation.decision_ids, again.decision_ids)
        self.assertEqual(split_sort_key("00000001"), split_sort_key("00000001"))
        self.assertNotEqual(split_sort_key("00000001"), split_sort_key("00000002"))

    def test_ledger_rows_are_forbidden(self) -> None:
        ledger = (ROOT / "docs" / "exposure-ledger.md").read_text(encoding="utf-8")
        for task_id in ("00576224", "007bbfb7", "e3721c99"):
            self.assertIn(task_id, ledger)
        self.assertIn("00576224", FORBIDDEN_DECISION_OR_SEALED_IDS)
        self.assertIn("007bbfb7", FORBIDDEN_DECISION_OR_SEALED_IDS)
        self.assertIn("e3721c99", FORBIDDEN_DECISION_OR_SEALED_IDS)


if __name__ == "__main__":
    unittest.main()
