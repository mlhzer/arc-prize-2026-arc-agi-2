"""Development-only five-arm runner for singleton colour-shift search.

All five arms are generated before training solutions are loaded.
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
from arc_solver.color_singleton import (
    GENERATOR_VERSION,
    RANKING_VERSION,
    search_singleton_shifts,
    select_singleton_attempts,
)
from arc_solver.hypothesis import GENERATOR_VERSION as V1_GENERATOR_VERSION
from arc_solver.io import align_tasks_and_solutions, load_challenge_file, load_solution_file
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


EXPERIMENT_ID = "phase2-color-singleton-shift-search"
DECISION_CRITERION = "v4_numerator_strictly_greater_than_12"
RUN_ID = "phase2-color-singleton-shift-development-v1"
RECORDED = {"baseline": 2, "v1": 9, "v2": 12, "v3": 11}
RECORDED = {"baseline": 2, "v1": 9, "v2": 12, "v3": 11}


def _expect(condition: bool, message: str) -> None:
    if not condition:
        raise ArcValidationError(message)


def config_without_id(config: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in config.items() if key != "config_id"}


def tracked_git_state(repo: Path) -> dict[str, Any]:
    status = _git(repo, "status", "--porcelain", "--untracked-files=no")
    return {
        "commit": _git(repo, "rev-parse", "HEAD"),
        "tree": _git(repo, "rev-parse", "HEAD^{tree}"),
        "dirty": bool(status.strip()),
        "status": status,
    }


def validate_singleton_config(config: dict[str, Any]) -> None:
    _expect(config.get("schema_version") == SCHEMA_VERSION, "unsupported config schema")
    _expect(config.get("experiment_id") == EXPERIMENT_ID, "unexpected experiment_id")
    _expect(config.get("generator_version") == GENERATOR_VERSION, "unexpected generator")
    _expect(config.get("ranking_version") == RANKING_VERSION, "unexpected ranking version")
    _expect(config.get("run_id") == RUN_ID, "unexpected run id")
    _expect(config.get("decision_criterion") == DECISION_CRITERION, "unexpected decision criterion")
    _expect(config.get("baseline_generator_id") == GENERATOR_ID, "baseline generator changed")
    _expect(
        config.get("budget") == {"attempts": 2, "geometries": 8, "max_partial_assignments_per_task": 10000},
        "budget changed",
    )
    _expect(config.get("comparators", {}).get("v1", {}).get("generator_version") == V1_GENERATOR_VERSION, "v1 comparator changed")
    _expect(config.get("comparators", {}).get("v2", {}).get("generator_version") == V2_GENERATOR_VERSION, "v2 comparator changed")
    _expect(config.get("comparators", {}).get("v3", {}).get("recorded_development_numerator") == 11, "recorded v3 numerator changed")
    _expect(
        config.get("geometry_complexity") == {name: rank for name, rank in GEOMETRY_COMPLEXITY},
        "geometry complexity table changed",
    )
    block = config["development"]
    _expect(block["split_id"] == DEVELOPMENT_SPLIT_ID, "unexpected development split")
    _expect(block["task_count"] == 703 and len(block["task_ids"]) == 703, "unexpected task count")
    _expect(block["expected_test_output_count"] == 755, "unexpected output count")
    _expect(block["recorded_baseline_numerator"] == 2, "recorded baseline numerator changed")
    _expect(block["recorded_v3_numerator"] == 11, "development v3 numerator changed")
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


def _flags(rows: list[LabeledAttempt]) -> tuple[int, ...]:
    return tuple(item.correct for item in score_labeled_attempts(rows).output_scores)


def _delta(base: tuple[int, ...], trial: tuple[int, ...]) -> tuple[int, int]:
    new_solves = sum(1 for left, right in zip(base, trial, strict=True) if right == 1 and left == 0)
    regressions = sum(1 for left, right in zip(base, trial, strict=True) if right == 0 and left == 1)
    return new_solves, regressions


def _search_v2(tasks: tuple[Task, ...]):
    attempts = []
    for task in tasks:
        ranked = rank_translation_hypotheses(infer_translation_hypotheses(task))
        attempts.append(
            tuple(select_translation_attempts(test_input.input, ranked)[:2] for test_input in task.test)
        )
    return attempts


def _search_v3(tasks: tuple[Task, ...], max_nodes: int):
    attempts = []
    for task in tasks:
        result = search_color_shifts(task, max_nodes=max_nodes)
        attempts.append(
            tuple(select_color_shift_attempts(test_input.input, result.hypotheses)[:2] for test_input in task.test)
        )
    return attempts


def _search_v4(tasks: tuple[Task, ...], max_nodes: int):
    attempts = []
    rows = []
    for task in tasks:
        result = search_singleton_shifts(task, max_nodes=max_nodes)
        task_attempts = []
        for test_input in task.test:
            attempt_1, attempt_2, _sources, _distinct, selection = select_singleton_attempts(
                test_input.input, result.hypotheses
            )
            task_attempts.append((attempt_1, attempt_2, selection, len(result.hypotheses)))
        attempts.append(task_attempts)
        rows.append(
            {
                "budget_exhausted": result.budget_exhausted,
                "eligible_colour_count": result.eligible_colour_count,
                "hypothesis_count": len(result.hypotheses),
                "nodes": result.nodes,
                "search_status": result.search_status,
                "task_id": task.task_id,
            }
        )
    return attempts, rows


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
    validate_singleton_config(config)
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
    max_nodes = config["budget"]["max_partial_assignments_per_task"]
    baseline_generated = tuple(generate_task(task, settings) for task in selected)
    v1_searches = search_tasks(selected)
    v2_attempts = _search_v2(selected)
    v3_attempts = _search_v3(selected, max_nodes)
    v4_attempts, node_rows = _search_v4(selected, max_nodes)
    solutions = load_solution_file(data_dir / "arc-agi_training_solutions.json")
    align_tasks_and_solutions(challenges, solutions)
    selected_solutions = _by_ids(solutions, block["task_ids"])
    v1_comparison = score_generated(selected, v1_searches, baseline_generated, selected_solutions)
    v2_rows: list[LabeledAttempt] = []
    v3_rows: list[LabeledAttempt] = []
    v4_rows: list[LabeledAttempt] = []
    selection_counts = {"baseline_fallback": 0, "one_hypothesis_plus_fallback": 0, "two_hypotheses": 0}
    outputs_with_hypothesis = 0
    for task, solution, v2_task, v3_task, v4_task in zip(
        selected, selected_solutions, v2_attempts, v3_attempts, v4_attempts, strict=True
    ):
        for index, solution_grid in enumerate(solution.outputs):
            v2_rows.append(LabeledAttempt(task.task_id, index, v2_task[index][0], v2_task[index][1], solution_grid))
            v3_rows.append(LabeledAttempt(task.task_id, index, v3_task[index][0], v3_task[index][1], solution_grid))
            attempt_1, attempt_2, selection, hypothesis_count = v4_task[index]
            v4_rows.append(LabeledAttempt(task.task_id, index, attempt_1, attempt_2, solution_grid))
            selection_counts[selection] += 1
            if hypothesis_count >= 1:
                outputs_with_hypothesis += 1
    v2_report = score_labeled_attempts(v2_rows)
    v3_report = score_labeled_attempts(v3_rows)
    v4_report = score_labeled_attempts(v4_rows)
    baseline_flags = v1_comparison.baseline.correct
    v1_flags = v1_comparison.intervention.correct
    v2_flags = tuple(item.correct for item in v2_report.output_scores)
    v3_flags = tuple(item.correct for item in v3_report.output_scores)
    v4_flags = tuple(item.correct for item in v4_report.output_scores)
    paired = {
        "baseline": _delta(baseline_flags, v4_flags),
        "v1": _delta(v1_flags, v4_flags),
        "v2": _delta(v2_flags, v4_flags),
        "v3": _delta(v3_flags, v4_flags),
    }
    status_counts: dict[str, int] = {}
    for row in node_rows:
        status_counts[row["search_status"]] = status_counts.get(row["search_status"], 0) + 1
    histogram: dict[str, int] = {}
    for row in node_rows:
        histogram[str(row["hypothesis_count"])] = histogram.get(str(row["hypothesis_count"]), 0) + 1
    criterion_met = v4_report.numerator > 12
    metrics = {
        "baseline_numerator": v1_comparison.baseline.score.numerator,
        "baseline_score_ratio": v1_comparison.baseline.score.score_ratio,
        "budget_exhausted_tasks": sum(1 for row in node_rows if row["budget_exhausted"]),
        "complete_fit_tasks": status_counts.get("complete_fit", 0),
        "complete_no_fit_tasks": status_counts.get("complete_no_fit", 0),
        "criterion_met": criterion_met,
        "decision_criterion": DECISION_CRITERION,
        "denominator": v4_report.denominator,
        "evidence_class": "development",
        "exhausted_with_hypothesis_tasks": status_counts.get("budget_exhausted_with_hypothesis", 0),
        "exhausted_without_hypothesis_tasks": status_counts.get("budget_exhausted_without_hypothesis", 0),
        "hypothesis_count_histogram": histogram,
        "max_search_nodes_per_task": max(row["nodes"] for row in node_rows),
        "primary_metric": "exact_success_per_task_test_output_pass_at_2",
        "recorded_thresholds": RECORDED,
        "schema_version": SCHEMA_VERSION,
        "total_search_nodes": sum(row["nodes"] for row in node_rows),
        "v1_numerator": v1_comparison.intervention.score.numerator,
        "v1_score_ratio": v1_comparison.intervention.score.score_ratio,
        "v2_numerator": v2_report.numerator,
        "v2_score_ratio": v2_report.score_ratio,
        "v3_note": "The recorded v3 run scored 11/755 with 111 tasks at the 10000-node cap.",
        "v3_numerator": v3_report.numerator,
        "v3_score_ratio": v3_report.score_ratio,
        "v4_new_solves_vs_baseline": paired["baseline"][0],
        "v4_new_solves_vs_v1": paired["v1"][0],
        "v4_new_solves_vs_v2": paired["v2"][0],
        "v4_new_solves_vs_v3": paired["v3"][0],
        "v4_numerator": v4_report.numerator,
        "v4_outputs_with_hypothesis": outputs_with_hypothesis,
        "v4_regressions_vs_baseline": paired["baseline"][1],
        "v4_regressions_vs_v1": paired["v1"][1],
        "v4_regressions_vs_v2": paired["v2"][1],
        "v4_regressions_vs_v3": paired["v3"][1],
        "v4_score_ratio": v4_report.score_ratio,
        "v4_selection_counts": selection_counts,
        "v4_tasks_with_hypothesis": sum(1 for row in node_rows if row["hypothesis_count"] >= 1),
        "interpretation_limit": (
            "development evidence only, including 11 exposed training tasks; "
            "budget-exhausted tasks are not proofs of no hypothesis; "
            "a positive result does not reopen the consumed sealed split"
        ),
    }
    ended_utc = datetime.now(timezone.utc).isoformat()
    bundle = code_bundle(root)
    manifest = {
        "budget": config["budget"],
        "claim_scope": "development_diagnostic",
        "code_bundle_sha256": bundle["sha256"],
        "comparators": config["comparators"],
        "config_id": config["config_id"],
        "config_path": config_path.relative_to(root).as_posix(),
        "config_sha256": sha256_bytes(config_path.read_bytes()),
        "criterion_met": criterion_met,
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
        "hypothesis": (
            "Restricting colour-specific shifts to singleton foreground colours "
            "will improve exact output-level pass@2 over the existing methods "
            "on phase2-development-v1."
        ),
        "measurement": {
            "elapsed_seconds": time.perf_counter() - started,
            "ended_utc": ended_utc,
            "started_utc": started_utc,
        },
        "metrics": metrics,
        "ranking_version": RANKING_VERSION,
        "run_id": RUN_ID,
        "schema_version": SCHEMA_VERSION,
        "search_nodes_per_task": node_rows,
        "split": {
            "evidence_class": "development",
            "exposed_task_ids": block["exposed_task_ids"],
            "split_id": block["split_id"],
            "task_count": len(selected),
            "task_list_sha256": block["task_list_sha256"],
            "test_output_count": output_count,
        },
        "status": "success",
        "v3_reference": "v3 scored 11/755 with 111 tasks at the 10000-node cap",
    }
    artifact_dir.mkdir(parents=True, exist_ok=True)
    (artifact_dir / "metrics.json").write_bytes(_dump(metrics))
    (artifact_dir / "manifest.json").write_bytes(_dump(manifest))
    print(
        f"baseline {metrics['baseline_numerator']}/755 "
        f"v1 {metrics['v1_numerator']}/755 "
        f"v2 {metrics['v2_numerator']}/755 "
        f"v3 {metrics['v3_numerator']}/755 "
        f"v4 {metrics['v4_numerator']}/755 "
        f"exhausted {metrics['budget_exhausted_tasks']} criterion_met {criterion_met}"
    )
    print(f"artifacts={artifact_dir.relative_to(root).as_posix()}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the preregistered singleton colour-shift search.")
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
