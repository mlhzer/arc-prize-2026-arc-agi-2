"""Development-only runner for the preregistered translation search.

Generation of the Phase 1 baseline, Phase 2 v1, and Phase 2 v2 finishes
before solution labels are loaded. v1 modules are called, not edited.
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
from arc_solver.hypothesis import GENERATOR_VERSION as V1_GENERATOR_VERSION
from arc_solver.hypothesis import RANKING_VERSION as V1_RANKING_VERSION
from arc_solver.io import align_tasks_and_solutions, load_challenge_file, load_solution_file
from arc_solver.phase1_run import _git, code_bundle, repo_root, verify_data_package
from arc_solver.phase2 import (
    PAIR_SELECTION_VERSION,
    score_generated,
    search_tasks,
)
from arc_solver.phase2_split import (
    DEVELOPMENT_SPLIT_ID,
    task_list_sha256,
)
from arc_solver.scoring import LabeledAttempt, score_labeled_attempts
from arc_solver.translation import (
    GENERATOR_VERSION,
    RANKING_VERSION,
    UNSEEN_COLOR_POLICY,
    apply_translation_hypothesis,
    infer_translation_hypotheses,
    rank_translation_hypotheses,
    select_translation_attempts,
)
from arc_solver.transforms import GEOMETRY_COMPLEXITY
from arc_solver.types import ArcValidationError, Task, TaskSolutions


EXPERIMENT_ID = "phase2-bounded-translation-search"
DECISION_CRITERION = "v2_numerator_strictly_greater_than_v1_and_baseline"
RUN_ID = "phase2-translation-development-v1"
PARENT_RUN_ID = "phase2-development-v1"


def _expect(condition: bool, message: str) -> None:
    if not condition:
        raise ArcValidationError(message)


def config_without_id(config: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in config.items() if key != "config_id"}


def tracked_git_state(repo: Path) -> dict[str, Any]:
    commit = _git(repo, "rev-parse", "HEAD")
    tree = _git(repo, "rev-parse", "HEAD^{tree}")
    status = _git(repo, "status", "--porcelain", "--untracked-files=no")
    return {
        "commit": commit,
        "tree": tree,
        "dirty": bool(status.strip()),
        "status": status,
    }


def validate_translation_config(config: dict[str, Any]) -> None:
    _expect(config.get("schema_version") == SCHEMA_VERSION, "unsupported config schema")
    _expect(config.get("experiment_id") == EXPERIMENT_ID, "unexpected experiment_id")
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
        config.get("comparator", {}).get("generator_version") == V1_GENERATOR_VERSION,
        "v1 comparator generator changed",
    )
    _expect(
        config.get("comparator", {}).get("ranking_version") == V1_RANKING_VERSION,
        "v1 comparator ranking changed",
    )
    _expect(
        config.get("geometry_complexity") == {name: rank for name, rank in GEOMETRY_COMPLEXITY},
        "geometry complexity table changed",
    )
    _expect(
        config.get("budget") == {"attempts": 2, "geometries": 8, "translations": "all_legal_shifts"},
        "budget changed",
    )
    block = config["development"]
    _expect(block["split_id"] == DEVELOPMENT_SPLIT_ID, "unexpected development split id")
    _expect(block["evidence_class"] == "development", "unexpected development evidence class")
    _expect(block["task_count"] == 703, "unexpected development task count")
    _expect(len(block["task_ids"]) == 703, "development task list length changed")
    _expect(
        block["task_list_sha256"]
        == "64ab58e0e29bfeb22b234f8bc5c9f0282022893c241dc722a220fe53d3886401",
        "development task-list hash changed",
    )
    _expect(
        block["task_list_sha256"]
        == task_list_sha256(DEVELOPMENT_SPLIT_ID, "development", block["task_ids"]),
        "development task-list hash does not match the frozen IDs",
    )
    _expect(block["expected_test_output_count"] == 755, "unexpected development output count")
    _expect(
        config.get("config_id")
        == content_sha256("arc.config", SCHEMA_VERSION, config_without_id(config)),
        "config_id mismatch",
    )


def _tasks_for_role(tasks: tuple[Task, ...], task_ids: list[str]) -> tuple[Task, ...]:
    by_id = {task.task_id: task for task in tasks}
    missing = [task_id for task_id in task_ids if task_id not in by_id]
    if missing:
        raise ArcValidationError(f"development list names missing tasks: {missing[:3]}")
    return tuple(by_id[task_id] for task_id in task_ids)


def _solutions_for_role(
    solutions: tuple[TaskSolutions, ...], task_ids: list[str]
) -> tuple[TaskSolutions, ...]:
    by_id = {item.task_id: item for item in solutions}
    return tuple(by_id[task_id] for task_id in task_ids)


def _dump(value: Any) -> bytes:
    return (
        json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    ).encode("utf-8")


def _correct_flags(rows: list[LabeledAttempt]) -> tuple[int, ...]:
    report = score_labeled_attempts(rows)
    return tuple(item.correct for item in report.output_scores)


def _pair_delta(base: tuple[int, ...], trial: tuple[int, ...]) -> tuple[int, int, int]:
    new_solves = 0
    regressions = 0
    for left, right in zip(base, trial, strict=True):
        if right == 1 and left == 0:
            new_solves += 1
        elif right == 0 and left == 1:
            regressions += 1
    return new_solves, regressions, new_solves - regressions


def _coverage(tasks: tuple[Task, ...], searches: list[dict[str, Any]], solutions: tuple[TaskSolutions, ...], *, translated: bool) -> dict[str, Any]:
    histogram: dict[str, int] = {}
    tasks_with_hypothesis = 0
    tasks_with_two = 0
    outputs_with_hypothesis = 0
    oracle_hits = 0
    selection_counts = {
        "baseline_fallback": 0,
        "one_hypothesis_plus_fallback": 0,
        "two_hypotheses": 0,
    }
    for task, search, solution in zip(tasks, searches, solutions, strict=True):
        count = search["hypothesis_count"]
        histogram[str(count)] = histogram.get(str(count), 0) + 1
        if count >= 1:
            tasks_with_hypothesis += 1
        if count >= 2:
            tasks_with_two += 1
        for attempt, solution_grid in zip(search["attempts"], solution.outputs, strict=True):
            if attempt["hypothesis_count"] >= 1:
                outputs_with_hypothesis += 1
            selection_counts[attempt["selection"]] += 1
            test_input = task.test[attempt["test_index"]].input
            if translated:
                hit = any(
                    apply_translation_hypothesis(hypothesis, test_input) == solution_grid
                    for hypothesis in search["hypotheses"]
                )
            else:
                from arc_solver.hypothesis import apply_hypothesis

                hit = any(
                    apply_hypothesis(hypothesis, test_input) == solution_grid
                    for hypothesis in search["hypotheses"]
                )
            if hit:
                oracle_hits += 1
    return {
        "hypothesis_histogram": histogram,
        "oracle_hits": oracle_hits,
        "outputs_with_hypothesis": outputs_with_hypothesis,
        "selection_counts": selection_counts,
        "tasks_with_hypothesis": tasks_with_hypothesis,
        "tasks_with_two_hypotheses": tasks_with_two,
    }


def _search_v2(tasks: tuple[Task, ...]) -> list[dict[str, Any]]:
    searches = []
    for task in tasks:
        ranked = rank_translation_hypotheses(infer_translation_hypotheses(task))
        attempts = []
        for test_index, test_input in enumerate(task.test):
            attempt_1, attempt_2, sources, distinct_count, selection = select_translation_attempts(
                test_input.input, ranked
            )
            attempts.append(
                {
                    "attempt_1": attempt_1,
                    "attempt_2": attempt_2,
                    "hypothesis_count": len(ranked),
                    "selection": selection,
                    "sources": sources,
                    "test_index": test_index,
                    "distinct_grids": distinct_count,
                }
            )
        searches.append(
            {
                "attempts": attempts,
                "hypothesis_count": len(ranked),
                "hypotheses": ranked,
            }
        )
    return searches


def _search_v1_rows(searches) -> list[dict[str, Any]]:
    rows = []
    for search in searches:
        attempts = []
        for attempt in search.attempts:
            attempts.append(
                {
                    "attempt_1": attempt.attempt_1,
                    "attempt_2": attempt.attempt_2,
                    "hypothesis_count": attempt.hypothesis_count,
                    "selection": attempt.selection,
                    "test_index": attempt.test_index,
                }
            )
        rows.append(
            {
                "attempts": attempts,
                "hypothesis_count": len(search.hypotheses),
                "hypotheses": search.hypotheses,
            }
        )
    return rows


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
    validate_translation_config(config)
    data_dir = root / "Data" / "arc-prize-2026-arc-agi-2-data"
    package = verify_data_package(root, data_dir)
    challenges = load_challenge_file(data_dir / "arc-agi_training_challenges.json")
    block = config["development"]
    selected = _tasks_for_role(challenges, block["task_ids"])
    output_count = sum(len(task.test) for task in selected)
    _expect(output_count == block["expected_test_output_count"], "development test-output count mismatch")
    settings = BaselineSettings(
        config_id=config["config_id"],
        generator_id=GENERATOR_ID,
        seed=0,
        round_index=0,
        budget=(("attempts", 2), ("geometries", 8)),
        provenance=(
            ("evidence_class", "development"),
            ("experiment_id", EXPERIMENT_ID),
        ),
    )
    # All three arms are generated before any solution file is read.
    baseline_generated = tuple(generate_task(task, settings) for task in selected)
    v1_searches = search_tasks(selected)
    v2_searches = _search_v2(selected)
    solutions = load_solution_file(data_dir / "arc-agi_training_solutions.json")
    align_tasks_and_solutions(challenges, solutions)
    selected_solutions = _solutions_for_role(solutions, block["task_ids"])
    v1_comparison = score_generated(selected, v1_searches, baseline_generated, selected_solutions)
    baseline_flags = v1_comparison.baseline.correct
    v1_flags = v1_comparison.intervention.correct
    v2_rows: list[LabeledAttempt] = []
    for task, solution, search in zip(selected, selected_solutions, v2_searches, strict=True):
        for index, solution_grid in enumerate(solution.outputs):
            attempt = search["attempts"][index]
            v2_rows.append(
                LabeledAttempt(
                    task.task_id,
                    index,
                    attempt["attempt_1"],
                    attempt["attempt_2"],
                    solution_grid,
                )
            )
    v2_report = score_labeled_attempts(v2_rows)
    v2_flags = _correct_flags(v2_rows)
    versus_v1 = _pair_delta(v1_flags, v2_flags)
    versus_baseline = _pair_delta(baseline_flags, v2_flags)
    _expect(versus_v1[2] == v2_report.numerator - v1_comparison.intervention.score.numerator, "v2-v1 delta mismatch")
    _expect(versus_baseline[2] == v2_report.numerator - v1_comparison.baseline.score.numerator, "v2-baseline delta mismatch")
    denominator = v2_report.denominator
    _expect(denominator == 755, "scored denominator is not the preregistered 755")
    criterion_met = (
        v2_report.numerator > v1_comparison.intervention.score.numerator
        and v2_report.numerator > v1_comparison.baseline.score.numerator
    )
    v1_coverage = _coverage(selected, _search_v1_rows(v1_searches), selected_solutions, translated=False)
    v2_coverage = _coverage(selected, v2_searches, selected_solutions, translated=True)
    metrics = {
        "baseline_denominator": denominator,
        "baseline_numerator": v1_comparison.baseline.score.numerator,
        "baseline_score_ratio": v1_comparison.baseline.score.score_ratio,
        "criterion_met": criterion_met,
        "decision_criterion": DECISION_CRITERION,
        "evidence_class": "development",
        "primary_metric": "exact_success_per_task_test_output_pass_at_2",
        "schema_version": SCHEMA_VERSION,
        "v1_denominator": denominator,
        "v1_numerator": v1_comparison.intervention.score.numerator,
        "v1_score_ratio": v1_comparison.intervention.score.score_ratio,
        "v1_selection_counts": v1_coverage["selection_counts"],
        "v2_denominator": denominator,
        "v2_hypothesis_histogram": v2_coverage["hypothesis_histogram"],
        "v2_minus_baseline": versus_baseline[2],
        "v2_minus_v1": versus_v1[2],
        "v2_new_solves_vs_baseline": versus_baseline[0],
        "v2_new_solves_vs_v1": versus_v1[0],
        "v2_numerator": v2_report.numerator,
        "v2_oracle_at_pool_numerator": v2_coverage["oracle_hits"],
        "v2_outputs_with_hypothesis": v2_coverage["outputs_with_hypothesis"],
        "v2_regressions_vs_baseline": versus_baseline[1],
        "v2_regressions_vs_v1": versus_v1[1],
        "v2_score_ratio": v2_report.score_ratio,
        "v2_selection_counts": v2_coverage["selection_counts"],
        "v2_tasks_with_hypothesis": v2_coverage["tasks_with_hypothesis"],
        "v2_tasks_with_two_hypotheses": v2_coverage["tasks_with_two_hypotheses"],
        "interpretation_limit": (
            "development evidence only; a positive result is not generalization "
            "and does not reopen the consumed sealed split"
        ),
    }
    ended_utc = datetime.now(timezone.utc).isoformat()
    bundle = code_bundle(root)
    manifest = {
        "baseline_generator_id": GENERATOR_ID,
        "budget": config["budget"],
        "claim_scope": "development_diagnostic",
        "code_bundle_sha256": bundle["sha256"],
        "comparator_v1": config["comparator"],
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
        "failure_category": None,
        "generator_version": GENERATOR_VERSION,
        "git_commit": state["commit"],
        "git_dirty_tracked": state["dirty"],
        "git_tree": state["tree"],
        "hypothesis": (
            "Adding a single demonstration-consistent spatial translation to the "
            "existing exact-fit geometry and global-colour-map search will increase "
            "exact pass@2 success on the established development split, relative to "
            "both the Phase 1 baseline and the original Phase 2 method."
        ),
        "measurement": {
            "elapsed_seconds": time.perf_counter() - started,
            "ended_utc": ended_utc,
            "started_utc": started_utc,
        },
        "metrics": metrics,
        "pair_selection_version": PAIR_SELECTION_VERSION,
        "parent_run_id": PARENT_RUN_ID,
        "ranking_version": RANKING_VERSION,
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
        "unseen_color_policy": "identity",
    }
    artifact_dir.mkdir(parents=True, exist_ok=True)
    metrics_path = artifact_dir / "metrics.json"
    manifest_path = artifact_dir / "manifest.json"
    metrics_path.write_bytes(_dump(metrics))
    manifest_path.write_bytes(_dump(manifest))
    print(
        f"baseline {metrics['baseline_numerator']}/{denominator} "
        f"v1 {metrics['v1_numerator']}/{denominator} "
        f"v2 {metrics['v2_numerator']}/{denominator} "
        f"v2_minus_v1 {metrics['v2_minus_v1']} "
        f"criterion_met {criterion_met}"
    )
    print(f"artifacts={artifact_dir.relative_to(root).as_posix()}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the preregistered Phase-2 translation search.")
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
