"""Development-split rule and frozen configuration tests."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from arc_solver.canon import DOMAIN_CONFIG, DOMAIN_TASK_LIST, SCHEMA_VERSION, content_sha256
from arc_solver.phase1_run import config_without_id, task_list_payload, validate_config
from arc_solver.split import (
    EXPLICIT_TARGET_TASK_IDS,
    MIN_DEVELOPMENT_TASKS,
    select_phase1_development_tasks,
    special_handling_ids,
)
from arc_solver.types import ArcValidationError, Task, TestInput, TrainPair


ROOT = Path(__file__).resolve().parents[1]


def g(*rows: tuple[int, ...]) -> tuple[tuple[int, ...], ...]:
    return tuple(rows)


def make_task(task_id: str, test_count: int = 1) -> Task:
    return Task(
        task_id=task_id,
        train=(TrainPair(g((1,)), g((1,))),),
        test=tuple(TestInput(g((index + 1,))) for index in range(test_count)),
    )


class SplitRuleTests(unittest.TestCase):
    def test_rule_excludes_explicit_targets_and_keeps_a_multi_test_prefix(self) -> None:
        tasks = [make_task("00576224"), make_task("0d3d703e")]
        for index in range(MIN_DEVELOPMENT_TASKS - 1):
            tasks.append(make_task(f"{index + 1:08x}"))
        tasks.append(make_task("0000002a", test_count=2))
        tasks.sort(key=lambda item: item.task_id)
        selected = select_phase1_development_tasks(tasks)
        self.assertGreaterEqual(len(selected), MIN_DEVELOPMENT_TASKS)
        self.assertTrue(any(len(task.test) > 1 for task in selected))
        self.assertNotIn("00576224", [task.task_id for task in selected])
        self.assertNotIn("0d3d703e", [task.task_id for task in selected])
        self.assertEqual(
            [task.task_id for task in selected],
            sorted(task.task_id for task in selected),
        )

    def test_unsorted_and_impossible_inputs_fail(self) -> None:
        tasks = [make_task("00000002"), make_task("00000001", test_count=2)]
        with self.assertRaises(ArcValidationError):
            select_phase1_development_tasks(tasks)
        short = [make_task(f"{index + 1:08x}") for index in range(4)]
        with self.assertRaises(ArcValidationError):
            select_phase1_development_tasks(short)

    def test_explicit_target_rows_are_marked_in_the_ledger(self) -> None:
        ledger = (ROOT / "docs" / "exposure-ledger.md").read_text(encoding="utf-8")
        for task_id in EXPLICIT_TARGET_TASK_IDS:
            matched = [
                line
                for line in ledger.splitlines()
                if line.startswith(f"| {task_id} ")
            ]
            self.assertEqual(len(matched), 1)
            self.assertIn("explicit_target", matched[0])


class ConfigTests(unittest.TestCase):
    def test_frozen_config_matches_its_identity(self) -> None:
        path = ROOT / "configs" / "phase1-development.json"
        if not path.is_file():
            self.skipTest("configuration is created with the baseline commit")
        config = json.loads(path.read_text(encoding="utf-8"))
        validate_config(config)
        self.assertEqual(config["evidence_class"], "development")
        self.assertNotIn("00576224", config["task_ids"])
        self.assertNotIn("0d3d703e", config["task_ids"])
        self.assertGreaterEqual(len(config["task_ids"]), MIN_DEVELOPMENT_TASKS)
        self.assertEqual(
            config["task_list_sha256"],
            content_sha256(
                DOMAIN_TASK_LIST,
                SCHEMA_VERSION,
                task_list_payload(config["split_id"], config["task_ids"]),
            ),
        )
        self.assertEqual(
            config["config_id"],
            content_sha256(DOMAIN_CONFIG, SCHEMA_VERSION, config_without_id(config)),
        )
        self.assertEqual(
            tuple(config["included_special_handling_task_ids"]),
            special_handling_ids(config["task_ids"]),
        )


if __name__ == "__main__":
    unittest.main()
