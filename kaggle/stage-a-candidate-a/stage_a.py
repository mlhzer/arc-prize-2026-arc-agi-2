#!/usr/bin/env python3
"""Non-scored Candidate A Stage-A infrastructure entry point.

Set one visible GPU before importing the benchmark. This is not a competition
submission and does not read ARC data or write submission.json.

The official Kaggle usage text for
qwen-lm/qwen2.5-coder/transformers/14b-instruct-awq/1 mounts that variation at
/kaggle/input/qwen2.5-coder/transformers/14b-instruct-awq/1.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path


os.environ["CUDA_VISIBLE_DEVICES"] = "0"

BUNDLE = Path(__file__).resolve().parent
OFFICIAL_MODEL_MOUNT = Path("/kaggle/input/qwen2.5-coder/transformers/14b-instruct-awq/1")
MODEL_SOURCE = "qwen-lm/qwen2.5-coder/transformers/14b-instruct-awq/1"


def _candidate_directories(root: Path) -> list[Path]:
    if not root.is_dir():
        return []
    found: list[Path] = []
    seen: set[Path] = set()
    for marker in root.rglob("model.safetensors.index.json"):
        package = marker.parent
        resolved = package.resolve()
        if resolved in seen:
            continue
        if marker.is_file() and (package / "config.json").is_file():
            seen.add(resolved)
            found.append(package)
    return found


def select_verified_package(manifest_path: Path, *, search_root: Path | None = None) -> tuple[Path | None, dict]:
    """Return the single package whose portable hashes match the frozen manifest."""

    from verify_hf_model_package import verify_package

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    override = os.environ.get("STAGE_A_MODEL_DIR")
    if override:
        candidates = [Path(override)]
        selection = "STAGE_A_MODEL_DIR"
    elif OFFICIAL_MODEL_MOUNT.is_dir() and (OFFICIAL_MODEL_MOUNT / "model.safetensors.index.json").is_file():
        candidates = [OFFICIAL_MODEL_MOUNT]
        selection = "official_model_mount"
    else:
        candidates = _candidate_directories(search_root or Path("/kaggle/input"))
        selection = "unique_manifest_match"
    attempts = []
    matches: list[Path] = []
    for candidate in candidates:
        result = verify_package(
            candidate,
            expect_model_type="qwen2",
            expect_architecture="Qwen2ForCausalLM",
            expect_quantization="awq",
            source_revision="eb3172f06a6d6b3a15f08947b0668d782e4d2d2c",
            artifact_manifest=manifest,
        )
        attempts.append({"path": str(candidate), "status": result["status"], "errors": result["errors"]})
        if result["status"] == "PASS":
            matches.append(candidate)
            passing = result
    if len(matches) != 1:
        return None, {
            "manifest_schema_version": 4,
            "verifier_version": "portable-load-bearing-v1",
            "status": "FAIL",
            "failure_category": "artifact_mismatch",
            "model_source": MODEL_SOURCE,
            "selection_mode": selection,
            "candidate_count": len(candidates),
            "match_count": len(matches),
            "attempts": attempts,
            "errors": [
                "refusing to load a model because the mounted package did not uniquely match Candidate A"
            ],
        }
    passing["selected_path"] = str(matches[0])
    passing["selection_mode"] = selection
    passing["model_source"] = MODEL_SOURCE
    return matches[0], passing


def main() -> int:
    sys.path.insert(0, str(BUNDLE))
    from hf_causal_lm_gpu_benchmark import main as benchmark_main
    from verify_hf_model_package import atomic_write

    working = Path("/kaggle/working") if Path("/kaggle/working").is_dir() else BUNDLE / "working"
    working.mkdir(parents=True, exist_ok=True)
    package, report = select_verified_package(BUNDLE / "candidate-a-artifact.json")
    atomic_write(
        working / "candidate-a-verifier.json",
        (json.dumps(report, indent=2, ensure_ascii=False) + "\n").encode("utf-8"),
    )
    if package is None or report.get("status") != "PASS":
        print("FAIL: mounted model did not uniquely match the frozen Candidate A manifest", file=sys.stderr)
        return 1
    return benchmark_main(
        [
            "--model-dir",
            str(package),
            "--artifact-manifest",
            str(BUNDLE / "candidate-a-artifact.json"),
            "--profile",
            str(BUNDLE / "candidate-a-profile.json"),
            "--profile-id",
            "candidate-a-stage-a-greedy-v1",
            "--expected-quantization",
            "awq",
            "--placement",
            "single",
            "--warmup-runs",
            "1",
            "--measure-runs",
            "3",
            "--max-new-tokens",
            "120",
            "--json-output",
            str(working / "candidate-a-stage-a.json"),
        ]
    )


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        raise SystemExit(130)
