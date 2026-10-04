"""Optional integration against the ignored local official package."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from arc_solver.io import align_tasks_and_solutions, load_challenge_file, load_solution_file
from arc_solver.phase1_run import verify_data_package
from arc_solver.split import select_phase1_development_tasks


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "Data" / "arc-prize-2026-arc-agi-2-data"
CHALLENGES = DATA / "arc-agi_training_challenges.json"


@unittest.skipUnless(CHALLENGES.is_file(), "official training data is not present")
class OfficialDataTests(unittest.TestCase):
    def test_package_hashes_and_development_rule(self) -> None:
        records = verify_data_package(ROOT, DATA)
        self.assertEqual(len(records), 6)
        tasks = load_challenge_file(CHALLENGES)
        solutions = load_solution_file(DATA / "arc-agi_training_solutions.json")
        align_tasks_and_solutions(tasks, solutions)
        selected = select_phase1_development_tasks(tasks)
        config_path = ROOT / "configs" / "phase1-development.json"
        if config_path.is_file():
            import json

            config = json.loads(config_path.read_text(encoding="utf-8"))
            self.assertEqual(
                [task.task_id for task in selected],
                config["task_ids"],
            )


if __name__ == "__main__":
    unittest.main()
