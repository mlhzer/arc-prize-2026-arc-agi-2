"""Run the frozen Phase-2 exact-fit experiment.

Invoke it as a package, from the repository root:

    .\\.venv\\Scripts\\python.exe run_phase2.py --config configs/phase2-experiment.json --role decision --artifact-dir local-artifacts/phase2-decision-v1

``run_phase2.py`` puts ``src/`` on the import path. It does not put
``src/arc_solver/`` ahead of the standard library.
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
from arc_solver.hypothesis import (
    GENERATOR_VERSION,
    RANKING_VERSION,
    UNSEEN_COLOR_POLICY,
)
from arc_solver.io import align_tasks_and_solutions, load_challenge_file, load_solution_file
from arc_solver.phase1_run import code_bundle, git_state, repo_root, verify_data_package
from arc_solver.phase2 import PAIR_SELECTION_VERSION, score_generated, search_tasks
from arc_solver.phase2_split import (
    DECISION_SPLIT_ID,
    DEVELOPMENT_SPLIT_ID,
    SEALED_SPLIT_ID,
    SPLIT_DOMAIN,
    SPLIT_RULE_ID,
    allocate_training_ids,
    task_list_sha256,
)
from arc_solver.transforms import GEOMETRY_COMPLEXITY
from arc_solver.types import ArcValidationError, Task, TaskSolutions


EXPERIMENT_ID = "phase2-exact-fit-transform-search"
DECISION_CRITERION = "intervention_numerator_strictly_greater_than_baseline"
ROLES = {
    "development": ("development", DEVELOPMENT_SPLIT_ID),
    "decision": ("decision", DECISION_SPLIT_ID),
    "sealed": ("sealed_local_confirmation", SEALED_SPLIT_ID),
}


def _expect(condition: bool, message: str) -> None:
    if not condition:
        raise ArcValidationError(message)


def config_without_id(config: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in config.items() if key != "config_id"}


def validate_phase2_config(config: dict[str, Any], tasks: tuple[Task, ...]) -> None:
    _expect(config.get("schema_version") == SCHEMA_VERSION, "unsupported config schema")
    _expect(config.get("experiment_id") == EXPERIMENT_ID, "unexpected experiment_id")
    _expect(config.get("split_rule_id") == SPLIT_RULE_ID, "unexpected split rule")
    _expect(config.get("split_domain") == SPLIT_DOMAIN, "unexpected split domain")
    _expect(config.get("generator_version") == GENERATOR_VERSION, "unexpected generator")
    _expect(config.get("ranking_version") == RANKING_VERSION, "unexpected ranking version")
    _expect(
        config.get("pair_selection_version") == PAIR_SELECTION_VERSION,
        "unexpected pair-selection version",
    )
    _expect(config.get("unseen_color_policy") == UNSEEN_COLOR_POLICY, "unexpected unseen-color policy")
    _expect(config.get("decision_criterion") == DECISION_CRITERION, "unexpected decision criterion")
    _expect(config.get("baseline_generator_id") == GENERATOR_ID, "baseline generator changed")
    _expect(
        config.get("baseline")
        == {
            "attempt_1": {"algorithm": "identity", "version": "1"},
            "attempt_2": {"algorithm": "rotate_180", "version": "1"},
        },
        "Phase-1 baseline definition changed",
    )
    _expect(
        config.get("geometry_complexity") == {name: rank for name, rank in GEOMETRY_COMPLEXITY},
        "geometry complexity table changed",
    )
    _expect(config.get("budget") == {"attempts": 2, "geometries": 8}, "budget changed")
    allocation = allocate_training_ids([task.task_id for task in tasks])
    expected = {
        "development": allocation.development_ids,
        "decision": allocation.decision_ids,
        "sealed": allocation.sealed_ids,
    }
    classes = {
        "development": "development",
        "decision": "decision",
        "sealed": "sealed_local_confirmation",
    }
    split_ids = {
        "development": DEVELOPMENT_SPLIT_ID,
        "decision": DECISION_SPLIT_ID,
        "sealed": SEALED_SPLIT_ID,
    }
    for name, ids in expected.items():
        block = config[name]
        _expect(block["task_ids"] == list(ids), f"{name} task list does not match the allocation rule")
        _expect(block["split_id"] == split_ids[name], f"unexpected {name} split id")
        _expect(block["evidence_class"] == classes[name], f"unexpected {name} evidence class")
        _expect(
            block["task_list_sha256"]
            == task_list_sha256(split_ids[name], classes[name], ids),
            f"{name} task-list hash mismatch",
        )
    _expect(
        config["development"]["exposed_task_ids"] == list(allocation.exposed_development_ids),
        "exposed development flags do not match the ledger",
    )
    _expect(
        config["counts"]
        == {
            "clean": allocation.clean_count,
            "decision": allocation.decision_count,
            "development": allocation.development_count,
            "exposed_in_development": len(allocation.exposed_development_ids),
            "sealed": allocation.sealed_count,
            "training": len(tasks),
        },
        "allocation counts changed",
    )
    _expect(
        config.get("config_id")
        == content_sha256("arc.config", SCHEMA_VERSION, config_without_id(config)),
        "config_id mismatch",
    )


def _tasks_for_role(tasks: tuple[Task, ...], task_ids: list[str]) -> tuple[Task, ...]:
    by_id = {task.task_id: task for task in tasks}
    return tuple(by_id[task_id] for task_id in task_ids)


def _solutions_for_role(solutions: tuple[TaskSolutions, ...], task_ids: list[str]) -> tuple[TaskSolutions, ...]:
    by_id = {item.task_id: item for item in solutions}
    return tuple(by_id[task_id] for task_id in task_ids)


def _dump(value: Any) -> bytes:
    return (
        json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    ).encode("utf-8")


def _metrics(comparison: Any, *, role: str) -> dict[str, Any]:
    denominator = comparison.baseline.score.denominator
    decision_pass = comparison.delta > 0
    return {
        "baseline_denominator": denominator,
        "baseline_numerator": comparison.baseline.score.numerator,
        "baseline_score_ratio": comparison.baseline.score.score_ratio,
        "decision_criterion": DECISION_CRITERION,
        "decision_criterion_applies": role == "decision",
        "delta_numerator": comparison.delta,
        "evidence_class": ROLES[role][0],
        "hypothesis_histogram": dict(comparison.hypothesis_histogram),
        "intervention_denominator": comparison.intervention.score.denominator,
        "intervention_numerator": comparison.intervention.score.numerator,
        "intervention_score_ratio": comparison.intervention.score.score_ratio,
        "new_solves": comparison.new_solves,
        "oracle_at_pool_denominator": denominator,
        "oracle_at_pool_note": "diagnostic only; any exact-fit hypothesis grid before fallback",
        "oracle_at_pool_numerator": comparison.oracle_hits,
        "outputs": denominator,
        "outputs_with_hypothesis": comparison.outputs_with_hypothesis,
        "pass_to_sealed_confirmation": decision_pass if role == "decision" else None,
        "primary_metric": "exact_success_per_task_test_output_pass_at_2",
        "regressions": comparison.regressions,
        "schema_version": SCHEMA_VERSION,
        "selection_counts": dict(comparison.selection_counts),
        "tasks": comparison.baseline.score.whole_task_denominator,
        "tasks_with_hypothesis": comparison.tasks_with_hypothesis,
        "tasks_with_two_hypotheses": comparison.tasks_with_two_hypotheses,
    }


def execute(config_path: Path, role: str, artifact_dir: Path, *, allow_dirty: bool) -> int:
    if role not in ROLES:
        raise ArcValidationError(f"unknown role: {role}")
    root = repo_root()
    config_path = (config_path if config_path.is_absolute() else root / config_path).resolve()
    artifact_dir = (artifact_dir if artifact_dir.is_absolute() else root / artifact_dir).resolve()
    artifact_dir.relative_to(root.resolve())
    started = time.perf_counter()
    started_utc = datetime.now(timezone.utc).isoformat()
    state = git_state(root)
    if state["dirty"] and not allow_dirty:
        print(state["status"], file=sys.stderr)
        print("FAIL: refusing to run from a dirty worktree", file=sys.stderr)
        return 2
    config = json.loads(config_path.read_text(encoding="utf-8"))
    data_dir = root / "Data" / "arc-prize-2026-arc-agi-2-data"
    package = verify_data_package(root, data_dir)
    challenges = load_challenge_file(data_dir / "arc-agi_training_challenges.json")
    validate_phase2_config(config, challenges)
    block = config[{"development": "development", "decision": "decision", "sealed": "sealed"}[role]]
    selected = _tasks_for_role(challenges, block["task_ids"])
    settings = BaselineSettings(
        config_id=config["config_id"],
        generator_id=GENERATOR_ID,
        seed=0,
        round_index=0,
        budget=(("attempts", 2), ("geometries", 8)),
        provenance=(
            ("evidence_class", ROLES[role][0]),
            ("experiment_id", EXPERIMENT_ID),
        ),
    )
    # Generation finishes before solution labels are loaded.
    searches = search_tasks(selected)
    baseline_generated = tuple(generate_task(task, settings) for task in selected)
    solutions = load_solution_file(data_dir / "arc-agi_training_solutions.json")
    align_tasks_and_solutions(challenges, solutions)
    selected_solutions = _solutions_for_role(solutions, block["task_ids"])
    comparison = score_generated(selected, searches, baseline_generated, selected_solutions)
    metrics = _metrics(comparison, role=role)
    metrics_bytes = _dump(metrics)
    ended_utc = datetime.now(timezone.utc).isoformat()
    bundle = code_bundle(root)
    manifest = {
        "baseline": config["baseline"],
        "baseline_generator_id": GENERATOR_ID,
        "budget": config["budget"],
        "claim_scope": (
            "decision_comparison"
            if role == "decision"
            else "development_diagnostic"
            if role == "development"
            else "sealed_confirmation_once"
        ),
        "code_bundle_sha256": bundle["sha256"],
        "config_id": config["config_id"],
        "config_path": config_path.relative_to(root).as_posix(),
        "config_sha256": sha256_bytes(config_path.read_bytes()),
        "data_package": {
            "files": package,
            "logical_relative_location": "Data/arc-prize-2026-arc-agi-2-data",
            "manifest_id": "arc-prize-2026-arc-agi-2-local-package-2026-10-04",
            "manifest_path": "docs/sources/data-source-manifest.json",
        },
        "decision_criterion": DECISION_CRITERION,
        "experiment_id": EXPERIMENT_ID,
        "exposure_ledger": {
            "path": "docs/exposure-ledger.md",
            "schema_version": 1,
            "sha256": sha256_file(str(root / "docs" / "exposure-ledger.md")),
        },
        "exposure_transition": _transition(role, metrics),
        "failure_category": None,
        "generator_version": GENERATOR_VERSION,
        "git_commit": state["commit"],
        "git_dirty": state["dirty"],
        "git_tree": state["tree"],
        "hypothesis": (
            "Exact-fit geometry plus one global color map improves per-output "
            "pass@2 over identity and rotate-180."
        ),
        "intervention": GENERATOR_VERSION,
        "measurement": {
            "elapsed_seconds": time.perf_counter() - started,
            "ended_utc": ended_utc,
            "started_utc": started_utc,
        },
        "metrics": metrics,
        "pair_selection_version": PAIR_SELECTION_VERSION,
        "parent_run_id": "phase1-baseline-identity-rotate180-v1",
        "ranking_version": RANKING_VERSION,
        "run_id": f"phase2-{role}-v1",
        "schema_version": SCHEMA_VERSION,
        "environment": {
            "machine": platform.machine(),
            "python": platform.python_version(),
            "python_implementation": platform.python_implementation(),
            "system": platform.system(),
            "system_release": platform.release(),
        },
        "split": {
            "evidence_class": block["evidence_class"],
            "exposed_task_ids": block.get("exposed_task_ids", []),
            "split_id": block["split_id"],
            "task_count": len(selected),
            "task_list_sha256": block["task_list_sha256"],
        },
        "status": "success",
        "unseen_color_policy": UNSEEN_COLOR_POLICY,
    }
    artifact_dir.mkdir(parents=True, exist_ok=True)
    (artifact_dir / "metrics.json").write_bytes(metrics_bytes)
    (artifact_dir / "manifest.json").write_bytes(_dump(manifest))
    print(
        f"{role} baseline {comparison.baseline.score.numerator}/{comparison.baseline.score.denominator} "
        f"intervention {comparison.intervention.score.numerator}/{comparison.intervention.score.denominator} "
        f"delta {comparison.delta}"
    )
    print(f"artifacts={artifact_dir.relative_to(root).as_posix()}")
    return 0


def _transition(role: str, metrics: dict[str, Any]) -> dict[str, Any]:
    if role == "development":
        return {
            "decision_opened": False,
            "sealed_opened": False,
            "set_status_after_run": "development_iterative",
        }
    if role == "decision":
        return {
            "decision_opened": True,
            "sealed_opened": False,
            "set_status_after_run": "decision_scored",
            "pass_to_sealed_confirmation": metrics["pass_to_sealed_confirmation"],
        }
    return {
        "decision_opened": True,
        "sealed_opened": True,
        "set_status_after_run": "sealed_confirmation_consumed",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the Phase-2 exact-fit experiment.")
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--role", choices=tuple(ROLES), required=True)
    parser.add_argument("--artifact-dir", type=Path, required=True)
    parser.add_argument("--allow-dirty", action="store_true")
    args = parser.parse_args(argv)
    try:
        return execute(
            args.config,
            args.role,
            args.artifact_dir,
            allow_dirty=args.allow_dirty,
        )
    except (ArcValidationError, OSError, subprocess.CalledProcessError, json.JSONDecodeError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
