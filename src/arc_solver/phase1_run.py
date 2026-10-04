"""Run the frozen Phase-1 development baseline.

Documented command, from the repository root:

    .\\.venv\\Scripts\\python.exe src\\arc_solver\\phase1_run.py --config configs/phase1-development.json --artifact-dir local-artifacts/phase1-baseline-identity-rotate180-v1

The command loads the configured training-derived development split, validates
it, generates two attempts from challenge inputs only, validates
submission.json, and only then scores known labels. A second identical run
must match the deterministic artifact bytes. Timestamps and elapsed time are
measurements, not identity.

Publish the compact evidence only from a clean run whose recorded commit is
still HEAD:

    .\\.venv\\Scripts\\python.exe src\\arc_solver\\phase1_run.py --publish-evidence local-artifacts/phase1-baseline-identity-rotate180-v1
"""

from __future__ import annotations

import sys

if __package__ in {None, ""}:
    def _dirname(path: str) -> str:
        trimmed = path.rstrip("\\/")
        cut = max(trimmed.rfind("\\"), trimmed.rfind("/"))
        return trimmed[:cut]

    def _same_dir(entry: str, target: str) -> bool:
        if not entry:
            return False
        return entry.rstrip("\\/").lower() == target.rstrip("\\/").lower()

    # Running this file as a script puts its directory on sys.path and would
    # shadow the standard-library types module with arc_solver/types.py.
    # Strip that directory before importing pathlib or argparse.
    _package_dir = _dirname(__file__)
    _src_dir = _dirname(_package_dir)
    sys.path[:] = [entry for entry in sys.path if not _same_dir(entry, _package_dir)]
    sys.path.insert(0, _src_dir)

import argparse
import hashlib
import json
import platform
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from arc_solver.baseline import (
    GENERATOR_ID,
    IDENTITY_ALGORITHM,
    IDENTITY_VERSION,
    ROTATE_180_ALGORITHM,
    ROTATE_180_VERSION,
    BaselineSettings,
    assemble_run,
    generate_task,
)
from arc_solver.canon import (
    DOMAIN_CONFIG,
    DOMAIN_TASK_LIST,
    SCHEMA_VERSION,
    content_sha256,
    sha256_bytes,
    sha256_file,
)
from arc_solver.io import align_tasks_and_solutions, load_challenge_file, load_solution_file
from arc_solver.split import (
    EXPLICIT_TARGET_TASK_IDS,
    MIN_DEVELOPMENT_TASKS,
    MIN_MULTI_TEST_TASKS,
    SPLIT_RULE_ID,
    select_phase1_development_tasks,
    special_handling_ids,
)
from arc_solver.types import (
    ArcValidationError,
    evaluation_payload,
    prediction_payload,
    proposal_payload,
)


EXPERIMENT_ID = "phase1-baseline-identity-rotate180"
RUN_ID = "phase1-baseline-identity-rotate180-v1"
METRIC_VERSION = "pass_at_2.output.v1"
CLAIM_SCOPE = "development_engineering_baseline_not_generalization"


def repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _git(repo: Path, *args: str) -> str:
    completed = subprocess.run(
        ["git", *args],
        cwd=repo,
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    return completed.stdout.strip()


def git_state(repo: Path) -> dict[str, Any]:
    commit = _git(repo, "rev-parse", "HEAD")
    tree = _git(repo, "rev-parse", "HEAD^{tree}")
    status = _git(repo, "status", "--porcelain", "--untracked-files=all")
    return {
        "commit": commit,
        "tree": tree,
        "dirty": bool(status),
        "status": status,
    }


def code_bundle(repo: Path) -> dict[str, Any]:
    files = sorted((repo / "src" / "arc_solver").glob("*.py"))
    entries = []
    for path in files:
        entries.append(
            {
                "path": path.relative_to(repo).as_posix(),
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            }
        )
    return {
        "files": entries,
        "sha256": content_sha256("arc.code_bundle", SCHEMA_VERSION, entries),
    }


def task_list_payload(split_id: str, task_ids: list[str]) -> dict[str, Any]:
    return {
        "evidence_class": "development",
        "selection_rule_id": SPLIT_RULE_ID,
        "split_id": split_id,
        "task_ids": task_ids,
    }


def config_without_id(config: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in config.items() if key != "config_id"}


def _expect(condition: bool, message: str) -> None:
    if not condition:
        raise ArcValidationError(message)


def validate_config(config: dict[str, Any]) -> None:
    _expect(config.get("schema_version") == SCHEMA_VERSION, "unsupported config schema")
    _expect(config.get("experiment_id") == EXPERIMENT_ID, "unexpected experiment_id")
    _expect(config.get("split_id") == SPLIT_RULE_ID, "unexpected split_id")
    _expect(config.get("evidence_class") == "development", "split must be a development set")
    _expect(config.get("generalization_claim") == "none", "this run makes no generalization claim")
    _expect(config.get("generator_id") == GENERATOR_ID, "unexpected generator_id")
    _expect(config.get("seed") == 0, "Phase-1 baseline seed must be 0")
    _expect(config.get("round") == 0, "Phase-1 baseline round must be 0")
    _expect(config.get("budget") == {"candidates": 2}, "budget must name candidates=2")
    _expect(
        config.get("determinism_policy") == "pure_functions_no_rng",
        "unexpected determinism policy",
    )
    _expect(
        config.get("attempt_1") == {"algorithm": IDENTITY_ALGORITHM, "version": IDENTITY_VERSION},
        "attempt_1 must be identity version 1",
    )
    _expect(
        config.get("attempt_2")
        == {"algorithm": ROTATE_180_ALGORITHM, "version": ROTATE_180_VERSION},
        "attempt_2 must be rotate_180 version 1",
    )
    rule = config.get("selection_rule")
    _expect(isinstance(rule, dict), "selection_rule must be an object")
    _expect(rule.get("id") == SPLIT_RULE_ID, "unexpected selection rule id")
    _expect(rule.get("order") == "lexicographic_training_task_id", "unexpected selection order")
    _expect(rule.get("exclude_exposure_class") == ["explicit_target"], "unexpected exclusion class")
    _expect(
        tuple(rule.get("excluded_task_ids", ())) == EXPLICIT_TARGET_TASK_IDS,
        "excluded task IDs do not match the explicit-target ledger rows",
    )
    _expect(rule.get("minimum_tasks") == MIN_DEVELOPMENT_TASKS, "unexpected minimum task count")
    _expect(
        rule.get("minimum_multi_test_tasks") == MIN_MULTI_TEST_TASKS,
        "unexpected minimum multi-test count",
    )
    source = config.get("source")
    _expect(isinstance(source, dict), "source must be an object")
    _expect(
        source.get("data_dir") == "Data/arc-prize-2026-arc-agi-2-data",
        "unexpected data directory",
    )
    _expect(
        source.get("challenges") == "arc-agi_training_challenges.json",
        "development challenges must be the training file",
    )
    _expect(
        source.get("solutions") == "arc-agi_training_solutions.json",
        "development solutions must be the training file",
    )
    _expect(source.get("role") == "training", "development source role must be training")
    task_ids = config.get("task_ids")
    _expect(isinstance(task_ids, list) and task_ids, "task_ids must be a non-empty list")
    expected_hash = content_sha256(
        DOMAIN_TASK_LIST,
        SCHEMA_VERSION,
        task_list_payload(config["split_id"], task_ids),
    )
    _expect(config.get("task_list_sha256") == expected_hash, "task-list hash mismatch")
    _expect(
        tuple(config.get("included_special_handling_task_ids", ()))
        == special_handling_ids(task_ids),
        "special-handling flags do not match the exposure ledger",
    )
    expected_config_id = content_sha256(
        DOMAIN_CONFIG, SCHEMA_VERSION, config_without_id(config)
    )
    _expect(config.get("config_id") == expected_config_id, "config_id mismatch")


def verify_data_package(repo: Path, data_dir: Path) -> list[dict[str, Any]]:
    manifest = json.loads(
        (repo / "docs" / "sources" / "data-source-manifest.json").read_text(encoding="utf-8")
    )
    used = {
        "arc-agi_training_challenges.json",
        "arc-agi_training_solutions.json",
    }
    records = []
    for item in manifest["files"]:
        filename = item["filename"]
        path = data_dir / filename
        if not path.is_file():
            raise ArcValidationError(f"missing official data file: {filename}")
        digest = sha256_file(str(path))
        size = path.stat().st_size
        if digest != item["sha256"] or size != item["size_bytes"]:
            raise ArcValidationError(f"official data file does not match the source manifest: {filename}")
        records.append(
            {
                "filename": filename,
                "sha256": digest,
                "size_bytes": size,
                "used_for_run": filename in used,
            }
        )
    return records


def _dump(value: Any) -> bytes:
    return (
        json.dumps(
            value,
            sort_keys=True,
            indent=2,
            ensure_ascii=False,
            allow_nan=False,
        )
        + "\n"
    ).encode("utf-8")


def _write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def _settings(config: dict[str, Any]) -> BaselineSettings:
    return BaselineSettings(
        config_id=config["config_id"],
        generator_id=config["generator_id"],
        seed=config["seed"],
        round_index=config["round"],
        budget=(("candidates", 2),),
        provenance=(
            ("evidence_class", "development"),
            ("exposure_policy", "explicit_target_excluded"),
            ("generalization_claim", "none"),
        ),
    )


def _records(result: Any) -> list[dict[str, Any]]:
    rows = []
    for proposal, prediction, evaluation in zip(
        result.proposals, result.predictions, result.evaluations, strict=True
    ):
        proposal_body = proposal_payload(proposal)
        proposal_body["proposal_id"] = proposal.proposal_id
        prediction_body = prediction_payload(prediction)
        prediction_body["prediction_id"] = prediction.prediction_id
        evaluation_body = evaluation_payload(evaluation)
        evaluation_body["evaluation_id"] = evaluation.evaluation_id
        rows.append(
            {
                "evaluation": evaluation_body,
                "prediction": prediction_body,
                "proposal": proposal_body,
            }
        )
    return rows


def _under_root(root: Path, path: Path) -> Path:
    candidate = path if path.is_absolute() else root / path
    resolved = candidate.resolve()
    resolved.relative_to(root.resolve())
    return resolved


def execute(config_path: Path, artifact_dir: Path, *, allow_dirty: bool) -> int:
    root = repo_root()
    config_path = _under_root(root, config_path)
    artifact_dir = _under_root(root, artifact_dir)
    started = time.perf_counter()
    started_utc = datetime.now(timezone.utc).isoformat()
    state = git_state(root)
    if state["dirty"] and not allow_dirty:
        print(state["status"], file=sys.stderr)
        print("FAIL: refusing to run from a dirty worktree", file=sys.stderr)
        return 2
    config = json.loads(config_path.read_text(encoding="utf-8"))
    validate_config(config)
    source = config["source"]
    data_dir = root / source["data_dir"]
    package = verify_data_package(root, data_dir)
    challenges = load_challenge_file(data_dir / source["challenges"])
    selected = select_phase1_development_tasks(challenges)
    _expect(
        [task.task_id for task in selected] == config["task_ids"],
        "configured development task list does not match the selection rule",
    )
    settings = _settings(config)
    generated = tuple(generate_task(task, settings) for task in selected)
    solutions = load_solution_file(data_dir / source["solutions"])
    align_tasks_and_solutions(challenges, solutions)
    solution_by_id = {item.task_id: item for item in solutions}
    selected_solutions = tuple(solution_by_id[task.task_id] for task in selected)
    result = assemble_run(selected, generated, selected_solutions)
    predictions = _dump({"records": _records(result), "schema_version": SCHEMA_VERSION})
    metrics = {
        "attempt_count": len(result.predictions),
        "denominator": result.score.denominator,
        "numerator": result.score.numerator,
        "prediction_count": len(result.predictions),
        "primary_metric": "exact_success_per_task_test_output_pass_at_2",
        "schema_version": SCHEMA_VERSION,
        "score_ratio": result.score.score_ratio,
        "task_count": len(selected),
        "whole_task_denominator": result.score.whole_task_denominator,
        "whole_task_numerator": result.score.whole_task_numerator,
    }
    metrics_bytes = _dump(metrics)
    ended_utc = datetime.now(timezone.utc).isoformat()
    elapsed = time.perf_counter() - started
    bundle = code_bundle(root)
    ledger_path = root / "docs" / "exposure-ledger.md"
    config_bytes = config_path.read_bytes()
    manifest = {
        "attempt_algorithms": {
            "attempt_1": config["attempt_1"],
            "attempt_2": config["attempt_2"],
        },
        "baseline": "none",
        "budgets": {"candidates": 2},
        "claim_scope": CLAIM_SCOPE,
        "code_bundle_sha256": bundle["sha256"],
        "code_bundle_files": bundle["files"],
        "config_id": config["config_id"],
        "config_path": config_path.relative_to(root).as_posix(),
        "config_sha256": sha256_bytes(config_bytes),
        "data_package": {
            "files": package,
            "logical_relative_location": source["data_dir"],
            "manifest_id": "arc-prize-2026-arc-agi-2-local-package-2026-10-04",
            "manifest_path": "docs/sources/data-source-manifest.json",
        },
        "determinism_policy": config["determinism_policy"],
        "deterministic_artifacts": {
            "metrics_sha256": sha256_bytes(metrics_bytes),
            "predictions_sha256": sha256_bytes(predictions),
            "submission_sha256": sha256_bytes(result.submission_bytes),
        },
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
            "sha256": sha256_file(str(ledger_path)),
        },
        "failure_category": None,
        "generator_id": GENERATOR_ID,
        "git_commit": state["commit"],
        "git_dirty": state["dirty"],
        "git_tree": state["tree"],
        "hypothesis": (
            "Identity plus one universal 180-degree rotation can emit two valid "
            "attempts for every development test output."
        ),
        "intervention": "phase1 model-free identity and rotate-180 baseline",
        "measurement": {
            "elapsed_seconds": elapsed,
            "ended_utc": ended_utc,
            "started_utc": started_utc,
        },
        "metric_version": METRIC_VERSION,
        "metrics": metrics,
        "parent_run_id": None,
        "representation_version": "phase1.direct_grid.v1",
        "run_id": RUN_ID,
        "schema_version": SCHEMA_VERSION,
        "seed": 0,
        "solver_version": GENERATOR_ID,
        "split": {
            "evidence_class": "development",
            "included_special_handling_task_ids": config[
                "included_special_handling_task_ids"
            ],
            "split_id": config["split_id"],
            "task_count": len(selected),
            "task_list_sha256": config["task_list_sha256"],
        },
        "status": "success",
    }
    _write(artifact_dir / "submission.json", result.submission_bytes)
    _write(artifact_dir / "predictions.json", predictions)
    _write(artifact_dir / "metrics.json", metrics_bytes)
    _write(artifact_dir / "manifest.json", _dump(manifest))
    print(
        "development pass@2: "
        f"numerator={result.score.numerator} "
        f"denominator={result.score.denominator} "
        f"score={result.score.score_ratio}"
    )
    print(f"claim_scope={CLAIM_SCOPE}")
    print(f"artifacts={artifact_dir.relative_to(root).as_posix()}")
    return 0


def publish_evidence(artifact_dir: Path) -> int:
    root = repo_root()
    artifact_dir = _under_root(root, artifact_dir)
    manifest = json.loads((artifact_dir / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get("git_dirty") is not False:
        print("FAIL: refusing to publish a dirty run", file=sys.stderr)
        return 1
    if manifest.get("status") != "success":
        print("FAIL: refusing to publish an unsuccessful run", file=sys.stderr)
        return 1
    state = git_state(root)
    if state["dirty"] or state["commit"] != manifest["git_commit"]:
        print(
            "FAIL: HEAD is no longer the clean implementation commit recorded by the run",
            file=sys.stderr,
        )
        return 1
    run_id = manifest["run_id"]
    evidence = root / "evidence" / "runs" / run_id
    metrics_bytes = (artifact_dir / "metrics.json").read_bytes()
    submission_bytes = (artifact_dir / "submission.json").read_bytes()
    predictions_bytes = (artifact_dir / "predictions.json").read_bytes()
    recorded = manifest["deterministic_artifacts"]
    _expect(sha256_bytes(metrics_bytes) == recorded["metrics_sha256"], "metrics hash drift")
    _expect(
        sha256_bytes(submission_bytes) == recorded["submission_sha256"],
        "submission hash drift",
    )
    _expect(
        sha256_bytes(predictions_bytes) == recorded["predictions_sha256"],
        "predictions hash drift",
    )
    manifest_bytes = _dump(manifest)
    _write(evidence / "manifest.json", manifest_bytes)
    _write(evidence / "metrics.json", metrics_bytes)
    logical_dir = artifact_dir.relative_to(root).as_posix()
    index = {
        "artifacts": [
            {
                "identity": True,
                "logical_path": f"{logical_dir}/submission.json",
                "sha256": recorded["submission_sha256"],
                "size_bytes": len(submission_bytes),
            },
            {
                "identity": True,
                "logical_path": f"{logical_dir}/predictions.json",
                "sha256": recorded["predictions_sha256"],
                "size_bytes": len(predictions_bytes),
            },
            {
                "identity": True,
                "logical_path": f"evidence/runs/{run_id}/metrics.json",
                "sha256": recorded["metrics_sha256"],
                "size_bytes": len(metrics_bytes),
            },
            {
                "identity": False,
                "logical_path": f"evidence/runs/{run_id}/manifest.json",
                "note": "Contains timestamps and elapsed runtime.",
                "sha256": sha256_bytes(manifest_bytes),
                "size_bytes": len(manifest_bytes),
            },
        ],
        "schema_version": SCHEMA_VERSION,
    }
    _write(evidence / "artifact-index.json", _dump(index))
    print(f"evidence=evidence/runs/{run_id}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the Phase-1 model-free baseline.")
    parser.add_argument("--config", type=Path)
    parser.add_argument("--artifact-dir", type=Path)
    parser.add_argument("--allow-dirty", action="store_true")
    parser.add_argument("--publish-evidence", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.publish_evidence is not None:
            return publish_evidence(args.publish_evidence)
        if args.config is None or args.artifact_dir is None:
            parser.error("--config and --artifact-dir are required")
        return execute(args.config, args.artifact_dir, allow_dirty=args.allow_dirty)
    except (ArcValidationError, OSError, subprocess.CalledProcessError, json.JSONDecodeError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
