"""Tests for the frozen compositional grid grammar."""

from __future__ import annotations

import inspect
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from arc_solver.composition import (
    PRIMITIVE_ORDER,
    CompositionHypothesis,
    apply_instruction,
    apply_program,
    components,
    d4_compatible_geometries,
    freeze_steps,
    infer_composition,
    instruction_palette,
    program_id,
    programs_for,
    rank_composition_hypotheses,
    select_composition_attempts,
)
from arc_solver.io import read_json_file, task_from_challenge
from arc_solver.transforms import geometry_ids
from arc_solver.translation import modal_color
from arc_solver.types import Grid, Task, TestInput, TrainPair, validate_grid


ROOT = Path(__file__).resolve().parents[1]


def grid(*rows: tuple[int, ...]) -> Grid:
    return validate_grid(tuple(rows))


def task(task_id: str, pairs: list[tuple[Grid, Grid]]) -> Task:
    return Task(
        task_id,
        tuple(TrainPair(left, right) for left, right in pairs),
        (TestInput(grid((0,))),),
    )


class PrimitiveTests(unittest.TestCase):
    def test_every_primitive_and_parameter_domain(self) -> None:
        instructions = instruction_palette((0, 1, 3))
        primitives = [item["primitive"] for item in instructions]
        self.assertEqual(primitives[:8], ["d4"] * 8)
        self.assertEqual([item["geometry_id"] for item in instructions[:8]], list(geometry_ids()))
        self.assertEqual(
            primitives[8:16],
            [
                "foreground_crop",
                "border_trim",
                "mirror_horizontal",
                "mirror_vertical",
                "tile",
                "tile",
                "tile",
                "tile",
            ],
        )
        self.assertEqual(
            [(item["row_factor"], item["column_factor"]) for item in instructions[12:16]],
            [(2, 2), (2, 3), (3, 2), (3, 3)],
        )
        self.assertEqual([item["colour"] for item in instructions[16:19]], [0, 1, 3])
        self.assertEqual(instructions[-1]["primitive"], "largest_component_crop")
        self.assertEqual(tuple(dict.fromkeys(item["primitive"] for item in instructions)), PRIMITIVE_ORDER)

    def test_enumeration_length_and_order(self) -> None:
        instructions = instruction_palette((0, 1))
        programs = programs_for(instructions)
        self.assertEqual(len(instructions), 19)
        self.assertEqual(len(programs), 19 + 19 * 19)
        self.assertEqual(programs[0], [{"geometry_id": "identity", "primitive": "d4"}])
        self.assertEqual(programs[18], [{"primitive": "largest_component_crop"}])
        self.assertEqual(programs[19][0]["geometry_id"], "identity")
        self.assertEqual(programs[19][1]["geometry_id"], "identity")

    def test_operations_and_composition_direction(self) -> None:
        source = grid((1, 2), (3, 4))
        self.assertEqual(
            apply_instruction({"primitive": "mirror_horizontal"}, source)[0],
            grid((1, 2, 2, 1), (3, 4, 4, 3)),
        )
        self.assertEqual(
            apply_instruction({"primitive": "mirror_vertical"}, source)[0],
            grid((1, 2), (3, 4), (3, 4), (1, 2)),
        )
        self.assertEqual(
            apply_instruction({"column_factor": 3, "primitive": "tile", "row_factor": 2}, source)[0],
            grid((1, 2, 1, 2, 1, 2), (3, 4, 3, 4, 3, 4), (1, 2, 1, 2, 1, 2), (3, 4, 3, 4, 3, 4)),
        )
        self.assertEqual(modal_color(grid((2, 1), (1, 2))), 1)
        masked, _reason = apply_instruction({"colour": 2, "primitive": "colour_mask"}, grid((1, 0), (2, 1)))
        self.assertEqual(masked, grid((1, 1), (2, 1)))
        self.assertEqual(len(components(grid((1, 0), (0, 1)), 0)), 2)
        largest, _reason = apply_instruction(
            {"primitive": "largest_component_crop"},
            grid((1, 1, 0), (0, 0, 0), (2, 2, 0)),
        )
        self.assertEqual(largest, grid((1, 1), (0, 0), (2, 2)))
        bordered = grid((0, 0, 0, 0), (0, 1, 1, 0), (0, 1, 1, 0), (0, 0, 0, 0))
        cropped = apply_program(freeze_steps([{"primitive": "foreground_crop"}]), bordered)
        mirrored_then_cropped = apply_program(
            freeze_steps([{"primitive": "mirror_horizontal"}, {"primitive": "foreground_crop"}]),
            bordered,
        )
        cropped_then_mirrored = apply_program(
            freeze_steps([{"primitive": "foreground_crop"}, {"primitive": "mirror_horizontal"}]),
            bordered,
        )
        self.assertEqual(cropped, grid((1, 1), (1, 1)))
        self.assertNotEqual(mirrored_then_cropped, cropped_then_mirrored)

    def test_invalid_empty_and_dimension_limits(self) -> None:
        self.assertEqual(apply_instruction({"primitive": "foreground_crop"}, grid((0, 0), (0, 0)))[1], "empty_foreground")
        self.assertEqual(
            apply_instruction({"primitive": "largest_component_crop"}, grid((0, 0), (0, 0)))[1],
            "empty_foreground",
        )
        self.assertEqual(apply_instruction({"primitive": "border_trim"}, grid((5, 5), (5, 5)))[1], "empty_grid")
        self.assertEqual(
            apply_instruction({"primitive": "border_trim"}, grid((0, 0, 0), (0, 1, 0), (0, 0, 0)))[0],
            grid((1,)),
        )
        self.assertIsNone(apply_instruction({"primitive": "mirror_horizontal"}, grid((1,) * 16))[0])
        wide = grid(tuple([1] * 11))
        self.assertEqual(apply_instruction({"column_factor": 3, "primitive": "tile", "row_factor": 2}, wide)[1], "dimension_limit")

    def test_shared_program_and_rejection(self) -> None:
        source = grid((0, 0, 0), (0, 1, 0), (0, 0, 0))
        kept = grid((1,))
        fitted = infer_composition(task("00000011", [(source, kept), (source, kept)]))
        self.assertTrue(any(item.steps == freeze_steps([{"primitive": "foreground_crop"}]) for item in fitted.hypotheses))
        rejected = infer_composition(task("00000012", [(source, kept), (source, source)]))
        self.assertFalse(any(item.steps == freeze_steps([{"primitive": "foreground_crop"}]) for item in rejected.hypotheses))

    def test_colour_mask_uses_the_union_of_training_inputs(self) -> None:
        left = grid((0, 1), (0, 0))
        right = grid((2, 2), (2, 2))
        sample = task("00000013", [(left, left), (right, right)])
        result = infer_composition(sample)
        mask = freeze_steps([{"colour": 1, "primitive": "colour_mask"}])
        self.assertTrue(any(item.steps == mask for item in result.hypotheses))
        absent = freeze_steps([{"colour": 2, "primitive": "colour_mask"}])
        self.assertFalse(any(item.steps == absent for item in result.hypotheses))

    def test_program_identity_ranking_and_fallback(self) -> None:
        steps = freeze_steps([{"primitive": "mirror_vertical"}])
        again = freeze_steps([{"primitive": "mirror_vertical"}])
        self.assertEqual(program_id(steps), program_id(again))
        later = CompositionHypothesis(
            1, "later", program_id(steps), "00000014", steps, 1, 5, "nontrivial", None, "phase2.compositional_grid_programs.v6"
        )
        earlier_steps = freeze_steps([{"geometry_id": "identity", "primitive": "d4"}])
        earlier = CompositionHypothesis(
            1, "earlier", program_id(earlier_steps), "00000014", earlier_steps, 1, 0, "identity", "identity", "phase2.compositional_grid_programs.v6"
        )
        self.assertEqual(rank_composition_hypotheses((later, earlier))[0].hypothesis_id, "earlier")
        source = grid((1, 2), (3, 4))
        _one, _two, sources, distinct, selection = select_composition_attempts(source, (earlier, earlier))
        self.assertEqual(distinct, 1)
        self.assertEqual(selection, "one_hypothesis_plus_fallback")
        self.assertEqual(sources[1], "phase1:rotate_180")
        identity, rotated, fallback_sources, none_count, fallback = select_composition_attempts(source, ())
        self.assertEqual(fallback, "baseline_fallback")
        self.assertEqual(none_count, 0)
        self.assertEqual(fallback_sources, ("phase1:identity", "phase1:rotate_180"))
        self.assertEqual(identity, source)
        self.assertNotEqual(identity, rotated)
        wide = grid((1,) * 16)
        mirror_steps = freeze_steps([{"primitive": "mirror_horizontal"}])
        skipped = CompositionHypothesis(
            1, "wide", program_id(mirror_steps), "00000015", mirror_steps, 1, 10, "nontrivial", None, "phase2.compositional_grid_programs.v6"
        )
        _left, _right, skipped_sources, _count, skipped_selection = select_composition_attempts(wide, (skipped,))
        self.assertEqual(skipped_selection, "baseline_fallback")
        self.assertEqual(skipped_sources[0], "phase1:identity")

    def test_inference_source_does_not_read_labels(self) -> None:
        source = inspect.getsource(infer_composition)
        self.assertNotIn("task.test", source)
        self.assertNotIn("load_solution_file", source)
        runner = (ROOT / "src" / "arc_solver" / "phase2_composition_run.py").read_text(encoding="utf-8")
        generate, _score = runner.split("def score_predictions", maxsplit=1)
        self.assertNotIn("load_solution_file", generate)


class AuditReproductionTests(unittest.TestCase):
    @unittest.skipUnless(
        (ROOT / "Data" / "arc-prize-2026-arc-agi-2-data" / "arc-agi_training_challenges.json").is_file(),
        "official training data is not present",
    )
    def test_nine_incremental_training_fits_and_exposed_task(self) -> None:
        config = json.loads(
            (ROOT / "configs" / "phase2-compositional-grid-programs-experiment.json").read_text(encoding="utf-8")
        )
        self.assertIn("1cf80156", config["development"]["exposed_task_ids"])
        recorded = config["audit_provenance"]["nontrivial_incremental_fits"]
        self.assertTrue(recorded["1cf80156"]["exposed"])
        challenges = read_json_file(ROOT / "Data" / "arc-prize-2026-arc-agi-2-data" / "arc-agi_training_challenges.json")
        for task_id, expected in recorded.items():
            sample = task_from_challenge(task_id, challenges[task_id])
            result = infer_composition(sample)
            self.assertEqual(result.status, "nontrivial_fit", task_id)
            first = next(item for item in result.hypotheses if item.fit_class == "nontrivial")
            self.assertEqual(program_id(first.steps), expected["program_id"])
            self.assertEqual(
                [dict(step) for step in first.steps],
                [dict(sorted(step.items())) for step in expected["steps"]],
            )
            self.assertEqual(bool(d4_compatible_geometries(sample)), False)
