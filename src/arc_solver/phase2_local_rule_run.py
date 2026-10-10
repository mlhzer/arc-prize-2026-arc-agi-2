"""Development-only six-arm runner for the repeated local-rule search.

Every arm is generated before training solutions are loaded.
Untracked files do not make the worktree dirty. A tracked modification does.
"""

from __future__ import annotations

import argparse
import json
import platform
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from arc_solver.baseline import GENERATOR_ID, BaselineSettings, generate_task
from arc_solver.canon import SCHEMA_VERSION, content_sha256, sha256_bytes, sha256_file
from arc_solver.color_shift import search_color_shifts, select_color_shift_attempts
from arc_solver.color_singleton import search_singleton_shifts, select_singleton_attempts
from arc_solver.hypothesis import GENERATOR_VERSION as V1_GENERATOR_VERSION
from arc_solver.io import align_tasks_and_solutions, load_challenge_file, load_solution_file
from arc_solver.local_rule import GENERATOR_VERSION, RANKING_VERSION, infer_local_rules, select_local_rule_attempts
from arc_solver.phase1_run import _git, code_bundle, repo_root, verify_data_package
from arc_solver.phase2 import score_generated, search_tasks
from arc_solver.phase2_split import DEVELOPMENT_SPLIT_ID, task_list_sha256
from arc_solver.scoring import LabeledAttempt, score_labeled_attempts
from arc_solver.translation import (
    GENERATOR_VERSION as V2_GENERATOR_VERSION,
    infer_translation_hypotheses,
    rank_translation_hypotheses,
    select_translation_attempts,
)
from arc_solver.transforms import GEOMETRY_COMPLEXITY
from arc_solver.types import ArcValidationError, Task, TaskSolutions


EXPERIMENT_ID = "phase2-repeated-local-rule-search"
DECISION_CRITERION = "v5_numerator_strictly_greater_than_12"
RUN_ID = "phase2-repeated-local-rule-development-v1"
RECORDED = {"baseline": 2, "v1": 9, "v2": 12, "v3": 11, "v4": 9}
RECORDED = {"baseline": 2, "v1": 9, "v2": 12, "v3": 11, "v4": 9}


def _expect(condition: bool, message: str) -> None:
    if not condition:
        raise ArcValidationError(message)


def tracked_git_state(repo: Path) -> dict[str, Any]:
    status = _git(repo, "status", "--porcelain", "--untracked-files=no")
    return {
        "commit": _git(repo, "rev-parse", "HEAD"),
        "tree": _git(repo, "rev-parse", "HEAD^{tree}"),
        "dirty": bool(status.strip()),
        "status": status,
    }


def config_without_id(config: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in config.items() if key != "config_id"}


def validate_local_rule_config(config: dict[str, Any]) -> None:
    _expect(config.get("schema_version") == SCHEMA_VERSION, "unsupported config schema")
    _expect(config.get("experiment_id") == EXPERIMENT_ID, "unexpected experiment_id")
    _expect(config.get("generator_version") == GENERATOR_VERSION, "unexpected generator")
    _expect(config.get("ranking_version") == RANKING_VERSION, "unexpected ranking version")
    _expect(config.get("run_id") == RUN_ID, "unexpected run id")
    _expect(config.get("decision_criterion") == DECISION_CRITERION, "unexpected decision criterion")
    _expect(config.get("baseline_generator_id") == GENERATOR_ID, "baseline generator changed")
    _expect(config.get("budget") == {"attempts": 2, "geometries": 8}, "budget changed")
    _expect(config.get("comparators", {}).get("v1", {}).get("generator_version") == V1_GENERATOR_VERSION, "v1 comparator changed")
    _expect(config.get("comparators", {}).get("v2", {}).get("generator_version") == V2_GENERATOR_VERSION, "v2 comparator changed")
    _expect(config.get("neighbourhood", {}).get("outside_sentinel") == -1, "sentinel changed")
    _expect(config.get("neighbourhood", {}).get("recurrence_minimum") == 2, "recurrence minimum changed")
    _expect(
        config.get("geometry_complexity") == {name: rank for name, rank in GEOMETRY_COMPLEXITY},
        "geometry complexity table changed",
    )
    block = config["development"]
    _expect(block["split_id"] == DEVELOPMENT_SPLIT_ID, "unexpected development split")
    _expect(block["task_count"] == 703 and len(block["task_ids"]) == 703, "unexpected task count")
    _expect(block["expected_test_output_count"] == 755, "unexpected output count")
    _expect(block["recorded_baseline_numerator"] == 2, "recorded baseline changed")
    _expect(block["recorded_v2_numerator"] == 12, "recorded v2 changed")
    _expect(block["recorded_v4_numerator"] == 9, "recorded v4 changed")
    _expect(
        block["task_list_sha256"] == "64ab58e0e29bfeb22b234f8bc5c9f0282022893c241dc722a220fe53d3886401",
        "development task-list hash changed",
    )
    _expect(
        block["task_list_sha256"] == task_list_sha256(DEVELOPMENT_SPLIT_ID, "development", block["task_ids"]),
        "development task-list hash does not match the frozen IDs",
    )
    _expect(len(block["exposed_task_ids"]) == 11, "unexpected exposed-task count")
    _expect(
        config.get("config_id") == content_sha256("arc.config", SCHEMA_VERSION, config_without_id(config)),
        "config_id mismatch",
    )


def _dump(value: Any) -> bytes:
    return (json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")


def _by_ids(items, task_ids: list[str]):
    by_id = {item.task_id: item for item in items}
    return tuple(by_id[task_id] for task_id in task_ids)


def _delta(base: tuple[int, ...], trial: tuple[int, ...]) -> tuple[int, int]:
    new_solves = sum(1 for left, right in zip(base, trial, strict=True) if right == 1 and left == 0)
    regressions = sum(1 for left, right in zip(base, trial, strict=True) if right == 0 and left == 1)
    return new_solves, regressions


def execute(config_path: Path, artifact_dir: Path, *, allow_dirty: bool) -> int:
    root = repo_root()
    config_path = (config_path if config_path.is_absolute() else root / config_path).resolve()
    artifact_dir = (artifact_dir if artifact_dir.is_absolute() else root / artifact_dir).resolve()
    artifact_dir.relative_to(root.resolve())
    started = time.perf_counter()
    started_utc = datetime.now(timezone.utc).isoformat()
    state = tracked_git_state(root)
    if state["dirty"] and not allow_dirty:
        print(state["status"], file=sys.stderr)
        print("FAIL: refusing to run with tracked modifications", file=sys.stderr)
        return 2
    config = json.loads(config_path.read_text(encoding="utf-8"))
    validate_local_rule_config(config)
    data_dir = root / "Data" / "arc-prize-2026-arc-agi-2-data"
    package = verify_data_package(root, data_dir)
    challenges = load_challenge_file(data_dir / "arc-agi_training_challenges.json")
    block = config["development"]
    selected = _by_ids(challenges, block["task_ids"])
    output_count = sum(len(task.test) for task in selected)
    _expect(output_count == 755, "development test-output count mismatch")
    settings = BaselineSettings(
        config_id=config["config_id"],
        generator_id=GENERATOR_ID,
        seed=0,
        round_index=0,
        budget=(("attempts", 2), ("geometries", 8)),
        provenance=(("evidence_class", "development"), ("experiment_id", EXPERIMENT_ID)),
    )
    max_nodes = 10_000
    baseline_generated = tuple(generate_task(task, settings) for task in selected)
    v1_searches = search_tasks(selected)
    v2_attempts = []
    v2_train_fit = []
    for task in selected:
        ranked = rank_translation_hypotheses(infer_translation_hypotheses(task))
        v2_train_fit.append(len(ranked) >= 1)
        v2_attempts.append(tuple(select_translation_attempts(item.input, ranked)[:2] for item in task.test))
    v3_attempts = []
    for task in selected:
        result = search_color_shifts(task, max_nodes=max_nodes)
        v3_attempts.append(tuple(select_color_shift_attempts(item.input, result.hypotheses)[:2] for item in task.test))
    v4_attempts = []
    for task in selected:
        result = search_singleton_shifts(task, max_nodes=max_nodes)
        v4_attempts.append(tuple(select_singleton_attempts(item.input, result.hypotheses)[:2] for item in task.test))
    v5_attempts = []
    coverage_rows = []
    for index, task in enumerate(selected):
        result = infer_local_rules(task)
        task_attempts = []
        for test_input in task.test:
            attempt_1, attempt_2, _sources, _distinct, selection = select_local_rule_attempts(
                test_input.input, result.hypotheses
            )
            task_attempts.append((attempt_1, attempt_2, selection, len(result.hypotheses)))
        v5_attempts.append(task_attempts)
        dimension_compatible = result.dimension_rejected < 8
        coverage_rows.append(
            {
                "dimension_compatible": dimension_compatible,
                "dimension_rejected": result.dimension_rejected,
                "hypothesis_count": len(result.hypotheses),
                "learned_rules": result.learned_rules,
                "recurring_signatures": result.recurring_signatures,
                "rule_rejected": result.rule_rejected,
                "search_status": "complete_fit" if result.hypotheses else "complete_no_fit",
                "task_id": task.task_id,
                "unique_signatures": result.unique_signatures,
                "v2_training_fit": v2_train_fit[index],
            }
        )
    solutions = load_solution_file(data_dir / "arc-agi_training_solutions.json")
    align_tasks_and_solutions(challenges, solutions)
    selected_solutions = _by_ids(solutions, block["task_ids"])
    v1_comparison = score_generated(selected, v1_searches, baseline_generated, selected_solutions)
    rows = {name: [] for name in ("v2", "v3", "v4", "v5")}
    packs = {"v2": v2_attempts, "v3": v3_attempts, "v4": v4_attempts, "v5": v5_attempts}
    selection_counts = {"baseline_fallback": 0, "one_hypothesis_plus_fallback": 0, "two_hypotheses": 0}
    outputs_with_hypothesis = 0
    for task_index, (task, solution) in enumerate(zip(selected, selected_solutions, strict=True)):
        for output_index, solution_grid in enumerate(solution.outputs):
            for name, attempts in packs.items():
                rows[name].append(
                    LabeledAttempt(
                        task.task_id,
                        output_index,
                        attempts[task_index][output_index][0],
                        attempts[task_index][output_index][1],
                        solution_grid,
                    )
                )
            _one, _two, selection, hypothesis_count = v5_attempts[task_index][output_index]
            selection_counts[selection] += 1
            if hypothesis_count >= 1:
                outputs_with_hypothesis += 1
    reports = {name: score_labeled_attempts(items) for name, items in rows.items()}
    flags = {
        "baseline": v1_comparison.baseline.correct,
        "v1": v1_comparison.intervention.correct,
        "v2": tuple(item.correct for item in reports["v2"].output_scores),
        "v3": tuple(item.correct for item in reports["v3"].output_scores),
        "v4": tuple(item.correct for item in reports["v4"].output_scores),
        "v5": tuple(item.correct for item in reports["v5"].output_scores),
    }
    actual = {
        "baseline": v1_comparison.baseline.score.numerator,
        "v1": v1_comparison.intervention.score.numerator,
        "v2": reports["v2"].numerator,
        "v3": reports["v3"].numerator,
        "v4": reports["v4"].numerator,
        "v5": reports["v5"].numerator,
    }
    if any(actual[name] != RECORDED[name] for name in RECORDED):
        print(f"FAIL: reproduced scores {actual} do not match recorded {RECORDED}", file=sys.stderr)
        return 1
    paired = {}
    for name in ("baseline", "v1", "v2", "v3", "v4"):
        new_solves, regressions = _delta(flags[name], flags["v5"])
        paired[name] = {"new_solves": new_solves, "regressions": regressions, "net": new_solves - regressions}
    dim_ok = [row for row in coverage_rows if row["dimension_compatible"]]
    metrics = {
        "baseline_numerator": actual["baseline"],
        "complete_fit_tasks": sum(1 for row in coverage_rows if row["search_status"] == "complete_fit"),
        "complete_no_fit_tasks": sum(1 for row in coverage_rows if row["search_status"] == "complete_no_fit"),
        "criterion_met": actual["v5"] > 12,
        "decision_criterion": DECISION_CRITERION,
        "denominator": 755,
        "dimension_compatible_tasks": len(dim_ok),
        "dimension_compatible_no_v2_fit_tasks": sum(1 for row in dim_ok if not row["v2_training_fit"]),
        "dimension_compatible_no_v2_but_v5_fit_tasks": sum(
            1 for row in dim_ok if (not row["v2_training_fit"]) and row["hypothesis_count"] >= 1
        ),
        "evidence_class": "development",
        "paired_vs_v5": paired,
        "primary_metric": "exact_success_per_task_test_output_pass_at_2",
        "recorded_thresholds": RECORDED,
        "schema_version": SCHEMA_VERSION,
        "v1_numerator": actual["v1"],
        "v2_numerator": actual["v2"],
        "v3_numerator": actual["v3"],
        "v4_numerator": actual["v4"],
        "v5_numerator": actual["v5"],
        "v5_outputs_with_hypothesis": outputs_with_hypothesis,
        "v5_score_ratio": reports["v5"].score_ratio,
        "v5_selection_counts": selection_counts,
        "v5_tasks_with_hypothesis": sum(1 for row in coverage_rows if row["hypothesis_count"] >= 1),
        "interpretation_limit": (
            "development evidence only, including 11 exposed training tasks; "
            "the same split has already been used by earlier experiments; "
            "a positive result does not reopen the consumed sealed split"
        ),
    }
    manifest = {
        "claim_scope": "development_diagnostic",
        "code_bundle_sha256": code_bundle(root)["sha256"],
        "config_id": config["config_id"],
        "config_path": config_path.relative_to(root).as_posix(),
        "config_sha256": sha256_bytes(config_path.read_bytes()),
        "criterion_met": metrics["criterion_met"],
        "data_package": {
            "files": package,
            "logical_relative_location": "Data/arc-prize-2026-arc-agi-2-data",
            "manifest_id": "arc-prize-2026-arc-agi-2-local-package-2026-10-04",
            "manifest_path": "docs/sources/data-source-manifest.json",
        },
        "decision_criterion": DECISION_CRITERION,
        "environment": {
            "machine": platform.machine(),
            "python": platform.python_version(),
            "python_implementation": platform.python_implementation(),
            "system": platform.system(),
            "system_release": platform.release(),
        },
        "experiment_id": EXPERIMENT_ID,
        "exposure_ledger": {
            "path": "docs/exposure-ledger.md",
            "schema_version": 1,
            "sha256": sha256_file(str(root / "docs" / "exposure-ledger.md")),
        },
        "generator_version": GENERATOR_VERSION,
        "git_commit": state["commit"],
        "git_dirty_tracked": state["dirty"],
        "git_tree": state["tree"],
        "measurement": {
            "elapsed_seconds": time.perf_counter() - started,
            "ended_utc": datetime.now(timezone.utc).isoformat(),
            "started_utc": started_utc,
        },
        "metrics": metrics,
        "ranking_version": RANKING_VERSION,
        "rule_coverage_per_task": coverage_rows,
        "run_id": RUN_ID,
        "schema_version": SCHEMA_VERSION,
        "split": {
            "evidence_class": "development",
            "exposed_task_ids": block["exposed_task_ids"],
            "split_id": block["split_id"],
            "task_count": len(selected),
            "task_list_sha256": block["task_list_sha256"],
            "test_output_count": output_count,
        },
        "status": "success",
    }
    artifact_dir.mkdir(parents=True, exist_ok=True)
    (artifact_dir / "metrics.json").write_bytes(_dump(metrics))
    (artifact_dir / "manifest.json").write_bytes(_dump(manifest))
    print(
        f"baseline {actual['baseline']}/755 v1 {actual['v1']}/755 v2 {actual['v2']}/755 "
        f"v3 {actual['v3']}/755 v4 {actual['v4']}/755 v5 {actual['v5']}/755 "
        f"criterion_met {metrics['criterion_met']}"
    )
    print(f"artifacts={artifact_dir.relative_to(root).as_posix()}")
    return 0


def _delta(base: tuple[int, ...], trial: tuple[int, ...]) -> tuple[int, int]:
    new_solves = sum(1 for left, right in zip(base, trial, strict=True) if right == 1 and left == 0)
    regressions = sum(1 for left, right in zip(base, trial, strict=True) if right == 0 and left == 1)
    return new_solves, regressions


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the preregistered repeated local-rule search.")
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--artifact-dir", type=Path, required=True)
    parser.add_argument("--allow-dirty", action="store_true")
    args = parser.parse_args(argv)
    try:
        return execute(args.config, args.artifact_dir, allow_dirty=args.allow_dirty)
    except (ArcValidationError, OSError, subprocess.CalledProcessError, json.JSONDecodeError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
