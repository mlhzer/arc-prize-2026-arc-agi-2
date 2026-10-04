#!/usr/bin/env python3
"""Non-scored Candidate A Stage-A infrastructure entry point.

Set one visible GPU before importing the benchmark. This is not a competition
submission and does not read ARC data or write submission.json.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path


os.environ["CUDA_VISIBLE_DEVICES"] = "0"

BUNDLE = Path(__file__).resolve().parent


def model_dir() -> Path:
    override = os.environ.get("STAGE_A_MODEL_DIR")
    if override:
        return Path(override)
    mounted = Path("/kaggle/input")
    if mounted.is_dir():
        for marker in mounted.rglob("model.safetensors.index.json"):
            if marker.is_file() and (marker.parent / "config.json").is_file():
                return marker.parent
    raise SystemExit("STAGE_A_MODEL_DIR is unset and no mounted model package was found")


def main() -> int:
    package = model_dir()
    sys.path.insert(0, str(BUNDLE))
    from verify_hf_model_package import main as verify_main
    from hf_causal_lm_gpu_benchmark import main as benchmark_main

    working = Path("/kaggle/working") if Path("/kaggle/working").is_dir() else BUNDLE / "working"
    working.mkdir(parents=True, exist_ok=True)
    verify_code = verify_main(
        [
            "--model-dir",
            str(package),
            "--expect-model-type",
            "qwen2",
            "--expect-architecture",
            "Qwen2ForCausalLM",
            "--expect-quantization",
            "awq",
            "--source-revision",
            "eb3172f06a6d6b3a15f08947b0668d782e4d2d2c",
            "--expect-artifact-manifest",
            str(BUNDLE / "candidate-a-artifact.json"),
            "--json-output",
            str(working / "candidate-a-verifier.json"),
        ]
    )
    if verify_code != 0:
        return verify_code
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
