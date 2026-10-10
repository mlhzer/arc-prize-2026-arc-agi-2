"""Development-only runner for the frozen compositional grammar.

Predictions for every arm are built before training solutions are loaded.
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
from arc_solver.composition import (
    GENERATOR_VERSION,
    PRIMITIVE_ORDER,
    RANKING_VERSION,
    TILE_FACTORS,
    d4_compatible_geometries,
    infer_composition,
    select_composition_attempts,
)
from arc_solver.hypothesis import GENERATOR_VERSION as V1_GENERATOR_VERSION
from arc_solver.io import align_tasks_and_solutions, load_challenge_file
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
from arc_solver.types import ArcValidationError


EXPERIMENT_ID = "phase2-compositional-grid-programs"
DECISION_CRITERION = "v6_numerator_strictly_greater_than_12"
RUN_ID = "phase2-compositional-grid-programs-development-v1"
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


def validate_composition_config(config: dict[str, Any]) -> None:
    _expect(config.get("schema_version") == SCHEMA_VERSION, "unsupported config schema")
    _expect(config.get("experiment_id") == EXPERIMENT_ID, "unexpected experiment_id")
    _expect(config.get("generator_version") == GENERATOR_VERSION, "unexpected generator")
    _expect(config.get("ranking_version") == RANKING_VERSION, "unexpected ranking version")
    _expect(config.get("run_id") == RUN_ID, "unexpected run id")
    _expect(config.get("decision_criterion") == DECISION_CRITERION, "unexpected decision criterion")
    _expect(config.get("baseline_generator_id") == GENERATOR_ID, "baseline generator changed")
    _expect(
        config.get("budget") == {"attempts": 2, "max_program_executions_per_task": 756, "max_program_length": 2},
        "budget changed",
    )
    _expect(config.get("grammar", {}).get("primitive_order") == list(PRIMITIVE_ORDER), "primitive order changed")
    _expect(config.get("grammar", {}).get("tile_factors") == list(TILE_FACTORS), "tile factors changed")
    _expect(config.get("grammar", {}).get("max_length") == 2, "program length changed")
    _expect(config.get("audit_provenance", {}).get("programs_generated") == 372392, "audit execution count changed")
    _expect(config.get("comparators", {}).get("v1", {}).get("generator_version") == V1_GENERATOR_VERSION, "v1 comparator changed")
    _expect(config.get("comparators", {}).get("v2", {}).get("generator_version") == V2_GENERATOR_VERSION, "v2 comparator changed")
    _expect(
        config.get("geometry_complexity") == {name: rank for name, rank in GEOMETRY_COMPLEXITY},
        "geometry complexity table changed",
    )
    block = config["development"]
    _expect(block["split_id"] == DEVELOPMENT_SPLIT_ID, "unexpected development split")
    _expect(block["task_count"] == 703 and len(block["task_ids"]) == 703, "unexpected task count")
    _expect(block["expected_test_output_count"] == 755, "unexpected output count")
    _expect(block["recorded_v2_numerator"] == 12, "recorded v2 changed")
    _expect(len(block["exposed_task_ids"]) == 11, "unexpected exposed-task count")
    _expect("1cf80156" in block["exposed_task_ids"], "exposed task 1cf80156 missing")
    _expect(
        block["task_list_sha256"] == "64ab58e0e29bfeb22b234f8bc5c9f0282022893c241dc722a220fe53d3886401",
        "development task-list hash changed",
    )
    _expect(
        block["task_list_sha256"] == task_list_sha256(DEVELOPMENT_SPLIT_ID, "development", block["task_ids"]),
        "development task-list hash does not match the frozen IDs",
    )
    _expect(
        config.get("config_id") == content_sha256("arc.config", SCHEMA_VERSION, config_without_id(config)),
        "config_id mismatch",
    )


def generate_predictions(
    config: dict[str, Any],
    tasks: tuple[Any, ...],
) -> dict[str, Any]:
    """Build every arm from challenges only."""

    block = config["development"]
    settings = BaselineSettings(
        config_id=config["config_id"],
        generator_id=GENERATOR_ID,
        seed=0,
        round_index=0,
        budget=(("attempts", 2), ("geometries", 8)),
        provenance=(("evidence_class", "development"), ("experiment_id", EXPERIMENT_ID)),
    )
    max_nodes = 10_000
    recorded_fits = config["audit_provenance"]["nontrivial_incremental_fits"]
    baseline_generated = []
    v1_searches = search_tasks(tasks)
    v2_attempts = []
    v3_attempts = []
    v4_attempts = []
    v6_attempts = []
    coverage_rows = []
    v2_ids = []
    incremental_ids = []
    programs_generated = 0
    programs_executed = 0
    successful_executions = 0
    unique_predictions = 0
    serialization_duplicates = 0
    budget_limited = 0
    for task in tasks:
        baseline_generated.append(generate_task(task, settings))
        ranked_v2 = rank_translation_hypotheses(infer_translation_hypotheses(task))
        if ranked_v2:
            v2_ids.append(task.task_id)
        v2_attempts.append(tuple(select_translation_attempts(item.input, ranked_v2)[:2] for item in task.test))
        v3_result = search_color_shifts(task, max_nodes=max_nodes)
        v3_attempts.append(tuple(select_color_shift_attempts(item.input, v3_result.hypotheses)[:2] for item in task.test))
        v4_result = search_singleton_shifts(task, max_nodes=max_nodes)
        v4_attempts.append(tuple(select_singleton_attempts(item.input, v4_result.hypotheses)[:2] for item in task.test))
        result = infer_composition(task, budget=config["budget"]["max_program_executions_per_task"])
        programs_generated += result.programs_generated
        programs_executed += result.programs_executed
        successful_executions += result.successful_executions
        unique_predictions += result.unique_predictions
        serialization_duplicates += result.serialization_duplicates
        if not result.search_finished:
            budget_limited += 1
        geometries = d4_compatible_geometries(task)
        task_attempts = []
        for test_input in task.test:
            attempt_1, attempt_2, _sources, _distinct, selection = select_composition_attempts(
                test_input.input, result.hypotheses
            )
            task_attempts.append((attempt_1, attempt_2, selection, len(result.hypotheses)))
        v6_attempts.append(task_attempts)
        nontrivial = [item for item in result.hypotheses if item.fit_class == "nontrivial"]
        if nontrivial and task.task_id not in v2_ids:
            incremental_ids.append(task.task_id)
            expected = recorded_fits[task.task_id]
            first = nontrivial[0]
            if [dict(step) for step in first.steps] != [dict(sorted(step.items())) for step in expected["steps"]]:
                raise ArcValidationError(f"shortest program drifted for {task.task_id}")
            if first.program_id != expected["program_id"]:
                raise ArcValidationError(f"program id drifted for {task.task_id}")
        coverage_rows.append(
            {
                "d4_dimension_compatible": bool(geometries),
                "exact_fit_programs": len(result.hypotheses),
                "failure_reasons": dict(result.failure_reasons),
                "fit_programs": [
                    {
                        "enumeration_index": item.enumeration_index,
                        "fit_class": item.fit_class,
                        "hypothesis_id": item.hypothesis_id,
                        "length": item.length,
                        "matched_geometry_id": item.matched_geometry_id,
                        "program_id": item.program_id,
                        "steps": [dict(step) for step in item.steps],
                    }
                    for item in result.hypotheses
                ],
                "nontrivial_programs": len(nontrivial),
                "programs_executed": result.programs_executed,
                "programs_generated": result.programs_generated,
                "search_finished": result.search_finished,
                "serialization_duplicates": result.serialization_duplicates,
                "status": result.status,
                "successful_executions": result.successful_executions,
                "task_id": task.task_id,
                "unique_predictions": result.unique_predictions,
                "v2_training_fit": bool(ranked_v2),
            }
        )
    audit_status = "matched"
    reasons = []
    if programs_generated != 372392 or programs_executed != 372392:
        audit_status = "mismatch"
        reasons.append(f"programs {programs_generated}/{programs_executed}")
    if budget_limited != 0:
        audit_status = "mismatch"
        reasons.append(f"budget_limited {budget_limited}")
    if len(v2_ids) != 12:
        audit_status = "mismatch"
        reasons.append(f"v2 training fits {len(v2_ids)}")
    if sum(not row["d4_dimension_compatible"] for row in coverage_rows) != 214:
        audit_status = "mismatch"
        reasons.append("d4 incompatible count")
    if sorted(incremental_ids) != sorted(recorded_fits):
        audit_status = "mismatch"
        reasons.append(f"incremental ids {incremental_ids}")
    return {
        "audit_reasons": reasons,
        "audit_status": audit_status,
        "baseline_generated": tuple(baseline_generated),
        "budget_limited": budget_limited,
        "coverage_rows": coverage_rows,
        "incremental_ids": incremental_ids,
        "programs_executed": programs_executed,
        "programs_generated": programs_generated,
        "serialization_duplicates": serialization_duplicates,
        "successful_executions": successful_executions,
        "unique_predictions": unique_predictions,
        "v1_searches": v1_searches,
        "v2_attempts": v2_attempts,
        "v2_ids": v2_ids,
        "v3_attempts": v3_attempts,
        "v4_attempts": v4_attempts,
        "v6_attempts": v6_attempts,
    }


def score_predictions(
    config: dict[str, Any],
    tasks: tuple[Any, ...],
    generated: dict[str, Any],
    *,
    root: Path,
    data_dir: Path,
    artifact_dir: Path,
    state: dict[str, Any],
    config_path: Path,
    started: float,
    started_utc: str,
) -> int:
    from arc_solver.io import load_solution_file

    package = verify_data_package(root, data_dir)
    challenges = load_challenge_file(data_dir / "arc-agi_training_challenges.json")
    solutions = load_solution_file(data_dir / "arc-agi_training_solutions.json")
    align_tasks_and_solutions(challenges, solutions)
    block = config["development"]
    by_solution = {item.task_id: item for item in solutions}
    selected_solutions = tuple(by_solution[task.task_id] for task in tasks)
    v1_comparison = score_generated(tasks, generated["v1_searches"], generated["baseline_generated"], selected_solutions)
    rows = {name: [] for name in ("v2", "v3", "v4", "v6")}
    packs = {
        "v2": generated["v2_attempts"],
        "v3": generated["v3_attempts"],
        "v4": generated["v4_attempts"],
        "v6": generated["v6_attempts"],
    }
    selection_counts = {"baseline_fallback": 0, "one_hypothesis_plus_fallback": 0, "two_hypotheses": 0}
    outputs_with_hypothesis = 0
    for task_index, (task, solution) in enumerate(zip(tasks, selected_solutions, strict=True)):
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
            _one, _two, selection, hypothesis_count = generated["v6_attempts"][task_index][output_index]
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
        "v6": tuple(item.correct for item in reports["v6"].output_scores),
    }
    actual = {
        "baseline": v1_comparison.baseline.score.numerator,
        "v1": v1_comparison.intervention.score.numerator,
        "v2": reports["v2"].numerator,
        "v3": reports["v3"].numerator,
        "v4": reports["v4"].numerator,
        "v6": reports["v6"].numerator,
    }
    if any(actual[name] != RECORDED[name] for name in RECORDED):
        print(f"FAIL: reproduced scores {actual} do not match recorded {RECORDED}", file=sys.stderr)
        return 1
    paired = {}
    for name in ("baseline", "v1", "v2", "v3", "v4"):
        new_solves = sum(1 for left, right in zip(flags[name], flags["v6"], strict=True) if right == 1 and left == 0)
        regressions = sum(1 for left, right in zip(flags[name], flags["v6"], strict=True) if right == 0 and left == 1)
        paired[name] = {"new_solves": new_solves, "regressions": regressions, "net": new_solves - regressions}
    correct_by_task: dict[str, list[int]] = {}
    for item in reports["v6"].output_scores:
        correct_by_task.setdefault(item.task_id, []).append(item.correct)
    audited_tasks = []
    for task_id, expected in config["audit_provenance"]["nontrivial_incremental_fits"].items():
        audited_tasks.append(
            {
                "correct_outputs": sum(correct_by_task.get(task_id, [])),
                "exposed": task_id in block["exposed_task_ids"],
                "output_count": len(correct_by_task.get(task_id, [])),
                "program_id": expected["program_id"],
                "task_id": task_id,
            }
        )
    metrics = {
        "audit_reconciliation": "matched",
        "baseline_numerator": actual["baseline"],
        "budget_limited_tasks": generated["budget_limited"],
        "criterion_met": actual["v6"] > 12,
        "decision_criterion": DECISION_CRITERION,
        "denominator": 755,
        "duplicate_predictions": generated["successful_executions"] - generated["unique_predictions"],
        "evidence_class": "development",
        "exact_fit_tasks": sum(1 for row in generated["coverage_rows"] if row["exact_fit_programs"] >= 1),
        "interpretation_limit": (
            "development evidence only, including 11 exposed training tasks; "
            "the same split has already been used by earlier experiments; "
            "a positive result does not reopen the consumed sealed split"
        ),
        "nontrivial_exact_fit_tasks": sum(1 for row in generated["coverage_rows"] if row["status"] == "nontrivial_fit"),
        "nontrivial_incremental_tasks": audited_tasks,
        "paired_vs_v6": paired,
        "primary_metric": "exact_success_per_task_test_output_pass_at_2",
        "programs_executed": generated["programs_executed"],
        "programs_generated": generated["programs_generated"],
        "recorded_thresholds": RECORDED,
        "schema_version": SCHEMA_VERSION,
        "serialization_duplicates": generated["serialization_duplicates"],
        "successful_executions": generated["successful_executions"],
        "unique_predictions": generated["unique_predictions"],
        "v1_numerator": actual["v1"],
        "v2_numerator": actual["v2"],
        "v2_training_fit_tasks": len(generated["v2_ids"]),
        "v3_numerator": actual["v3"],
        "v4_numerator": actual["v4"],
        "v6_numerator": actual["v6"],
        "v6_outputs_with_hypothesis": outputs_with_hypothesis,
        "v6_score_ratio": reports["v6"].score_ratio,
        "v6_selection_counts": selection_counts,
        "v6_tasks_with_hypothesis": sum(1 for row in generated["coverage_rows"] if row["exact_fit_programs"] >= 1),
    }
    manifest = {
        "audit_provenance": {
            "grammar_sha256": config["audit_provenance"]["grammar_sha256"],
            "programs_executed": 372392,
            "programs_generated": 372392,
            "script_sha256": config["audit_provenance"]["script_sha256"],
        },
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
        "program_coverage_per_task": generated["coverage_rows"],
        "ranking_version": RANKING_VERSION,
        "run_id": RUN_ID,
        "schema_version": SCHEMA_VERSION,
        "split": {
            "evidence_class": "development",
            "exposed_task_ids": block["exposed_task_ids"],
            "split_id": block["split_id"],
            "task_count": len(tasks),
            "task_list_sha256": block["task_list_sha256"],
            "test_output_count": sum(len(task.test) for task in tasks),
        },
        "status": "success",
    }
    artifact_dir.mkdir(parents=True, exist_ok=True)
    (artifact_dir / "metrics.json").write_bytes(_dump(metrics))
    (artifact_dir / "manifest.json").write_bytes(_dump(manifest))
    print(
        f"baseline {actual['baseline']}/755 v1 {actual['v1']}/755 v2 {actual['v2']}/755 "
        f"v3 {actual['v3']}/755 v4 {actual['v4']}/755 v6 {actual['v6']}/755 "
        f"criterion_met {metrics['criterion_met']}"
    )
    print(f"artifacts={artifact_dir.relative_to(root).as_posix()}")
    return 0


def _dump(value: Any) -> bytes:
    return (json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")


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
    validate_composition_config(config)
    data_dir = root / "Data" / "arc-prize-2026-arc-agi-2-data"
    challenges = load_challenge_file(data_dir / "arc-agi_training_challenges.json")
    by_id = {task.task_id: task for task in challenges}
    tasks = tuple(by_id[task_id] for task_id in config["development"]["task_ids"])
    if sum(len(task.test) for task in tasks) != 755:
        raise ArcValidationError("development test-output count mismatch")
    generated = generate_predictions(config, tasks)
    if generated["audit_status"] != "matched":
        print("FAIL: implementation coverage does not match the audited grammar", file=sys.stderr)
        print("; ".join(generated["audit_reasons"]), file=sys.stderr)
        return 1
    return score_predictions(
        config,
        tasks,
        generated,
        root=root,
        data_dir=data_dir,
        artifact_dir=artifact_dir,
        state=state,
        config_path=config_path,
        started=started,
        started_utc=started_utc,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the preregistered compositional grid-program experiment.")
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
