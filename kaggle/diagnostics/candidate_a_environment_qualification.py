#!/usr/bin/env python3
"""Short, non-scored Candidate A environment qualification.

This script lives outside the frozen Stage-A bundle. It does not modify that
bundle, write submission.json, read ARC data, enable networking, or install
packages. A successful result is not permission to start the full benchmark.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import platform
import sys
import tempfile
import time
import traceback
from pathlib import Path
from typing import Any


DIAGNOSTIC_NAME = "candidate-a-environment-qualification"
DIAGNOSTIC_VERSION = "1"
CANONICAL_DATASET_ID = "mlhzer/arc-agi-2-candidate-a-stage-a-execution-bundle"
MODEL_SOURCE = "qwen-lm/qwen2.5-coder/transformers/14b-instruct-awq/1"
PREVIOUSLY_OBSERVED_MODEL_PATH = (
    "/kaggle/input/models/qwen-lm/qwen2.5-coder/transformers/14b-instruct-awq/1"
)
ARTIFACT_ID = "qwen2.5-coder-14b-instruct-awq-eb3172f06a6d6b3a15f08947b0668d782e4d2d2c"
UPSTREAM_REVISION = "eb3172f06a6d6b3a15f08947b0668d782e4d2d2c"
FROZEN_MANIFEST_SHA256 = "a0d6f8ee6eb0daf3666ff0174afe000651dc1597b0307394bfb12e8f13dcac73"
PROFILE_ID = "candidate-a-stage-a-greedy-v1"
PROFILE_SHA256 = "0f508204937b6bac35c81f418475a8957c8aa210ce095ca723414db5e4e16e12"
DATASET_FILES = (
    "candidate-a-artifact.json",
    "candidate-a-profile.json",
    "compare_candidate_a_metadata.py",
    "hf_causal_lm_gpu_benchmark.py",
    "stage_a.py",
    "verify_hf_model_package.py",
)
DATASET_FILE_SHA256 = {
    "candidate-a-artifact.json": "faed9e991ed7d9c9a0b81b591975d40d6b9b3041bcd1ec19a6d48314f861754c",
    "candidate-a-profile.json": "0f508204937b6bac35c81f418475a8957c8aa210ce095ca723414db5e4e16e12",
    "compare_candidate_a_metadata.py": "e8c478d9558773e208e0e868a1e29ff2d5a95708523b6f373df563d8114c29dc",
    "hf_causal_lm_gpu_benchmark.py": "578a0970336d7ad313f2cc0615450a7d0950cf9f5e43e67dd2268d2cb02ebab2",
    "stage_a.py": "89c1ef279c404d6b7b5a451ce56c654d1bb73584e6510d96beb21f60e3fb7eff",
    "verify_hf_model_package.py": "b80d51ee64be7de57c8ae8cb18bf1e4b14acb62b01d15a0a2a2f9b01676a3d52",
}
HISTORICAL_DATASET_MARKERS = (
    "arc-agi-2-stage-a-source-bundle-5893488",
    "arc-prize-2026-arc-agi-2-58934880e43bc9d21d064137f24469a4df0b809d",
)
REQUIRED_MODEL_FILES = (
    "config.json",
    "generation_config.json",
    "tokenizer_config.json",
    "tokenizer.json",
    "vocab.json",
    "merges.txt",
    "model.safetensors.index.json",
)
KNOWN_METADATA_FILES = ("config.json", "generation_config.json", "tokenizer_config.json")
PREVIOUSLY_OBSERVED_METADATA_SHA256 = {
    "config.json": "0c174aa8d52f5dec4e2e0d4b3ec4b1ff261d16bb80b58f03c1c06528e6ed6640",
    "generation_config.json": "49472ee80149a1724e9e655debb3daa22115f42ee947507434e6ddd6fd9be100",
    "tokenizer_config.json": "5b5d4f65d0acd3b2d56a35b56d374a36cbc1c8fa5cf3f3febbbfabf22f359583",
}
FROZEN_PORTABLE_SHA256 = {
    "config.json": "af62852325fc708a05ee3fba8b7b0c53d352e2689870bff176098347fefa8ad0",
    "generation_config.json": "ecb757011810ba01e0b9987c652f44108d10c2b13b791a035cca84d3537148b8",
    "merges.txt": "599bab54075088774b1733fde865d5bd747cbcc7a547c5bc12610e874e26f5e3",
    "model-00001-of-00003.safetensors": "aacd6553a9ca787eb72d85761442afaaa02bc42d2ef677d9752060fb333aa0df",
    "model-00002-of-00003.safetensors": "735a941a5b54c0ea645df2642314e187c4d590ac08cb01b5150bf09330bbf4bb",
    "model-00003-of-00003.safetensors": "1c0174225b114921e13f0263c00d039f6609d6f25563fe100b13d92deb1a7b08",
    "model.safetensors.index.json": "ffa9ad9dba1428d7e924ab03ab51b28865ddfad58b60f4d3d786f4f811a723cc",
    "tokenizer.json": "c0382117ea329cdf097041132f6d735924b697924d6f6fc3945713e96ce87539",
    "tokenizer_config.json": "959e7f1d9a1b7641a6d6ce05ca97b75c7894fcb66cbe5a040406458fb1128ee4",
    "vocab.json": "ca10d7e9fb3ed18575dd1e277a2579c16d108e32f27439684afa0e10b1440910",
}
ENVIRONMENT_ALLOWLIST = (
    "CUDA_DEVICE_ORDER",
    "CUDA_MODULE_LOADING",
    "CUDA_VISIBLE_DEVICES",
    "HF_DATASETS_OFFLINE",
    "HF_HUB_DISABLE_TELEMETRY",
    "HF_HUB_OFFLINE",
    "KAGGLE_IS_COMPETITION_RERUN",
    "KAGGLE_KERNEL_RUN_TYPE",
    "NVIDIA_VISIBLE_DEVICES",
    "PYTHONHASHSEED",
    "PYTHONUNBUFFERED",
    "TOKENIZERS_PARALLELISM",
    "TRANSFORMERS_OFFLINE",
)
SECRET_NAME_MARKERS = ("AUTH", "COOKIE", "CREDENTIAL", "KEY", "PASSWD", "PASSWORD", "SECRET", "TOKEN")
TINY_USER_PROMPT = "Reply with the single word pong."
MAX_NEW_TOKENS = 8
QUALIFICATION_SEED = 42
STOP_INSTRUCTION = (
    "Do not run the full Stage-A benchmark until this JSON and Markdown result has been reviewed."
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while True:
            chunk = handle.read(8 * 1024 * 1024)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".partial", dir=path.parent)
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise


def write_json(path: Path, payload: dict[str, Any]) -> None:
    encoded = (json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")
    atomic_write(path, encoded)


def path_is_historical(path: Path) -> bool:
    rendered = path.as_posix()
    return any(marker in rendered for marker in HISTORICAL_DATASET_MARKERS)


def relevant_environment(environ: dict[str, str]) -> dict[str, str]:
    selected: dict[str, str] = {}
    for name in ENVIRONMENT_ALLOWLIST:
        if name not in environ:
            continue
        upper = name.upper()
        if any(marker in upper for marker in SECRET_NAME_MARKERS):
            continue
        selected[name] = environ[name]
    return selected


def offline_environment_state(environ: dict[str, str]) -> dict[str, Any]:
    return {
        "external_request_made": False,
        "HF_DATASETS_OFFLINE": environ.get("HF_DATASETS_OFFLINE"),
        "HF_HUB_OFFLINE": environ.get("HF_HUB_OFFLINE"),
        "TRANSFORMERS_OFFLINE": environ.get("TRANSFORMERS_OFFLINE"),
        "note": "No network probe was performed. Unset variables do not prove that internet is disabled.",
    }


def directory_listing(path: Path) -> dict[str, Any]:
    files: list[str] = []
    directories: list[str] = []
    for child in sorted(path.iterdir(), key=lambda item: item.name):
        if child.is_symlink():
            files.append(child.name) if child.is_file() else directories.append(child.name)
            continue
        if child.is_dir():
            directories.append(child.name)
        elif child.is_file():
            files.append(child.name)
    return {"directories": directories, "files": files}


def discover_datasets(input_root: Path) -> dict[str, Any]:
    exact: list[dict[str, Any]] = []
    rejected_historical: list[dict[str, Any]] = []
    rejected_not_flat: list[dict[str, Any]] = []
    historical_mounts: list[str] = []
    if not input_root.is_dir():
        return {
            "exact_roots": exact,
            "historical_mounts": historical_mounts,
            "input_root": str(input_root),
            "input_root_exists": False,
            "rejected_historical": rejected_historical,
            "rejected_not_flat": rejected_not_flat,
        }
    for current, dirnames, filenames in os.walk(input_root, followlinks=False):
        directory = Path(current)
        if path_is_historical(directory) and not path_is_historical(directory.parent):
            historical_mounts.append(str(directory))
        names = set(filenames)
        if not set(DATASET_FILES).issubset(names):
            continue
        if not all((directory / name).is_file() and not (directory / name).is_symlink() for name in DATASET_FILES):
            continue
        listing = directory_listing(directory)
        record = {
            "immediate_directories": listing["directories"],
            "immediate_files": listing["files"],
            "nested_directories_present": bool(listing["directories"]),
            "path": str(directory),
            "unexpected_files": [name for name in listing["files"] if name not in DATASET_FILES],
        }
        flat = not record["unexpected_files"] and not record["nested_directories_present"]
        if path_is_historical(directory):
            rejected_historical.append(record)
        elif not flat:
            rejected_not_flat.append(record)
        else:
            exact.append(record)
        dirnames[:] = [name for name in dirnames if name != "__pycache__"]
    return {
        "exact_roots": exact,
        "historical_mounts": historical_mounts,
        "input_root": str(input_root),
        "input_root_exists": True,
        "rejected_historical": rejected_historical,
        "rejected_not_flat": rejected_not_flat,
    }


def select_dataset(discovered: dict[str, Any]) -> dict[str, Any]:
    exact = discovered["exact_roots"]
    if len(exact) == 1:
        return {"path": exact[0]["path"], "status": "selected"}
    if len(exact) > 1:
        return {"paths": [item["path"] for item in exact], "status": "ambiguous"}
    if discovered["rejected_historical"]:
        return {"status": "historical_only"}
    return {"status": "missing"}


def dataset_file_report(root: Path) -> list[dict[str, Any]]:
    records = []
    for name in DATASET_FILES:
        path = root / name
        actual = sha256_file(path) if path.is_file() else None
        expected = DATASET_FILE_SHA256[name]
        records.append(
            {
                "expected_sha256": expected,
                "name": name,
                "sha256": actual,
                "sha256_matches_published_bundle": actual == expected,
                "size_bytes": path.stat().st_size if path.is_file() else None,
            }
        )
    return records


def quantization_problems(config: dict[str, Any]) -> list[str]:
    problems: list[str] = []
    if config.get("model_type") != "qwen2":
        problems.append("model_type")
    if config.get("architectures") != ["Qwen2ForCausalLM"]:
        problems.append("architectures")
    quant = config.get("quantization_config")
    if not isinstance(quant, dict):
        problems.append("quantization_config")
        return problems
    expected = {
        "bits": 4,
        "group_size": 128,
        "quant_method": "awq",
        "version": "gemm",
        "zero_point": True,
    }
    for key, value in expected.items():
        if quant.get(key) != value:
            problems.append(f"quantization_config.{key}")
    return problems


def assess_model_directory(path: Path) -> dict[str, Any] | None:
    if not path.is_dir() or path_is_historical(path):
        return None
    missing = [name for name in REQUIRED_MODEL_FILES if not (path / name).is_file()]
    if missing:
        return None
    try:
        config = json.loads((path / "config.json").read_text(encoding="utf-8"))
        index = json.loads((path / "model.safetensors.index.json").read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return None
    if not isinstance(config, dict) or not isinstance(index, dict):
        return None
    problems = quantization_problems(config)
    weight_map = index.get("weight_map")
    if not isinstance(weight_map, dict) or not weight_map:
        problems.append("weight_map")
        shards: list[str] = []
    else:
        shards = sorted({str(name) for name in weight_map.values()})
        for shard in shards:
            shard_path = path / shard
            if not shard.endswith(".safetensors") or not shard_path.is_file():
                problems.append(f"missing_shard:{shard}")
    if problems:
        return {"accepted": False, "path": str(path), "problems": problems}
    return {"accepted": True, "path": str(path), "problems": [], "shards": shards}


def discover_models(input_root: Path) -> dict[str, Any]:
    accepted: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    if input_root.is_dir():
        for current, dirnames, _filenames in os.walk(input_root, followlinks=False):
            assessed = assess_model_directory(Path(current))
            if assessed is not None:
                if assessed["accepted"]:
                    accepted.append(assessed)
                else:
                    rejected.append(assessed)
            dirnames[:] = [name for name in dirnames if name != "__pycache__"]
    return {"accepted": accepted, "rejected_identity": rejected}


def select_model(discovered: dict[str, Any]) -> dict[str, Any]:
    accepted = discovered["accepted"]
    if len(accepted) == 1:
        return {"path": accepted[0]["path"], "shards": accepted[0]["shards"], "status": "selected"}
    if len(accepted) > 1:
        return {"paths": [item["path"] for item in accepted], "status": "ambiguous"}
    return {"status": "missing"}


def classify_portable_file(name: str, actual_sha: str | None, frozen_sha: str) -> str:
    if actual_sha is None:
        return "missing_required_file"
    if actual_sha.lower() == frozen_sha.lower():
        return "exact_match"
    if name in KNOWN_METADATA_FILES:
        return "known_metadata_discrepancy"
    return "unexpected_load_bearing_mismatch"


def classify_identity(categories: list[str]) -> str:
    if not categories:
        return "INSUFFICIENT_EVIDENCE"
    if "unexpected_load_bearing_mismatch" in categories:
        return "UNEXPECTED_LOAD_BEARING_MISMATCH"
    if "missing_required_file" in categories:
        return "MISSING_REQUIRED_FILE"
    if "known_metadata_discrepancy" in categories:
        return "KNOWN_METADATA_DISCREPANCY"
    if all(item == "exact_match" for item in categories):
        return "EXACT_MATCH"
    return "INSUFFICIENT_EVIDENCE"


def compare_portable_files(model_dir: Path, expectations: dict[str, str]) -> dict[str, Any]:
    files: list[dict[str, Any]] = []
    for name in sorted(expectations):
        path = model_dir / name
        actual = sha256_file(path) if path.is_file() else None
        frozen = expectations[name]
        previous = PREVIOUSLY_OBSERVED_METADATA_SHA256.get(name)
        category = classify_portable_file(name, actual, frozen)
        record: dict[str, Any] = {
            "category": category,
            "frozen_sha256": frozen,
            "name": name,
            "sha256": actual,
            "size_bytes": path.stat().st_size if path.is_file() else None,
        }
        if previous is not None:
            record["matches_previously_observed_sha256"] = actual == previous if actual is not None else False
            record["previously_observed_sha256"] = previous
        files.append(record)
    identity = classify_identity([item["category"] for item in files])
    return {
        "files": files,
        "frozen_artifact_manifest_sha256": FROZEN_MANIFEST_SHA256,
        "identity": identity,
        "known_metadata_discrepancy_count": sum(item["category"] == "known_metadata_discrepancy" for item in files),
        "missing_count": sum(item["category"] == "missing_required_file" for item in files),
        "unexpected_mismatch_count": sum(item["category"] == "unexpected_load_bearing_mismatch" for item in files),
    }


def validate_runtime_observation(payload: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if not isinstance(payload, dict):
        return ["observation is not an object"]
    if payload.get("kind") != "observed_runtime_snapshot":
        errors.append("kind is not observed_runtime_snapshot")
    if payload.get("not_an_independently_verified_upstream_source") is not True:
        errors.append("observation is not marked as an unverified runtime snapshot")
    files = payload.get("files")
    if not isinstance(files, dict):
        errors.append("files missing")
        return errors
    for name in KNOWN_METADATA_FILES:
        item = files.get(name)
        if not isinstance(item, dict):
            errors.append(f"missing {name}")
            continue
        content = item.get("content_utf8")
        recorded = item.get("sha256")
        if not isinstance(content, str) or not isinstance(recorded, str):
            errors.append(f"{name} content or sha256 missing")
            continue
        if sha256_bytes(content.encode("utf-8")) != recorded.lower():
            errors.append(f"{name} sha256 does not match content")
    return errors


def qualification_classification(state: dict[str, Any]) -> str:
    if state.get("dataset") in {"ambiguous", "missing", "historical_only", "hash_mismatch"}:
        return "FAIL"
    if state.get("model") in {"ambiguous", "missing"}:
        return "FAIL"
    if state.get("dataset") != "selected" or state.get("model") != "selected":
        return "INCONCLUSIVE"
    identity = state.get("identity")
    if identity in {"UNEXPECTED_LOAD_BEARING_MISMATCH", "MISSING_REQUIRED_FILE"}:
        return "FAIL"
    if identity == "INSUFFICIENT_EVIDENCE":
        return "INCONCLUSIVE"
    execution = (
        state.get("tokenizer_loaded"),
        state.get("model_loaded"),
        state.get("gpu_placement_ok"),
        state.get("quantization_ok"),
        state.get("generation_ok"),
    )
    if any(item is False for item in execution):
        return "FAIL"
    if any(item is None for item in execution):
        return "INCONCLUSIVE"
    if identity == "EXACT_MATCH":
        return "PASS"
    if identity == "KNOWN_METADATA_DISCREPANCY":
        return "PASS_WITH_KNOWN_METADATA_DISCREPANCY"
    return "INCONCLUSIVE"


def classification_reason(classification: str, comparison: dict[str, Any] | None) -> str:
    reasons = {
        "PASS": "Dataset and model were uniquely identified, load-bearing hashes match the frozen manifest, and the tiny greedy generation completed on GPU.",
        "PASS_WITH_KNOWN_METADATA_DISCREPANCY": "The tiny greedy generation completed on GPU. The only load-bearing hash differences are in config.json, generation_config.json, and/or tokenizer_config.json. Those differences are not classified as corruption.",
        "FAIL": "The qualification did not uniquely identify the dataset and model, or loading, GPU placement, generation, or an unexpected load-bearing file failed.",
        "INCONCLUSIVE": "The diagnostic could not establish a reliable qualification conclusion.",
    }
    reason = reasons[classification]
    if comparison is None:
        return reason
    unrecognized = [
        item["name"]
        for item in comparison.get("files", [])
        if item.get("category") == "known_metadata_discrepancy" and item.get("matches_previously_observed_sha256") is False
    ]
    if unrecognized:
        reason += " Runtime hashes for " + ", ".join(unrecognized) + " also differ from the previously observed Kaggle hashes."
    return reason


def render_markdown(report: dict[str, Any]) -> str:
    dataset = report.get("dataset") or {}
    model = report.get("model") or {}
    lines = [
        "# Candidate A environment qualification",
        "",
        f"Classification: `{report.get('classification')}`",
        "",
        str(report.get("classification_reason", "")),
        "",
        STOP_INSTRUCTION,
        "",
        f"Dataset: `{dataset.get('path')}`",
        "",
        f"Model: `{model.get('path')}`",
        "",
        f"Identity: `{report.get('metadata_comparison', {}).get('identity')}`",
        "",
    ]
    differences = [
        item
        for item in report.get("metadata_comparison", {}).get("files", [])
        if isinstance(item, dict) and item.get("category") != "exact_match"
    ]
    if not differences:
        lines.append("No load-bearing hash differences were recorded.")
    for item in differences:
        lines.append(f"- `{item['name']}` {item['category']}")
    lines.extend(["", "This report is not a Stage-A benchmark result and not a competition score.", ""])
    return "\n".join(lines)


def exception_record(exc: BaseException) -> dict[str, str]:
    return {
        "message": str(exc),
        "traceback": "".join(traceback.format_exception(type(exc), exc, exc.__traceback__)),
        "type": type(exc).__name__,
    }


def output_is_protected(output: Path, protected: list[Path]) -> bool:
    resolved = output.resolve()
    for root in protected:
        root_resolved = root.resolve()
        if resolved == root_resolved or root_resolved in resolved.parents:
            return True
    return False


def load_frozen_compare_module(path: Path) -> Any:
    digest = sha256_file(path)
    if digest != DATASET_FILE_SHA256["compare_candidate_a_metadata.py"]:
        raise RuntimeError("refusing to import compare_candidate_a_metadata.py because its SHA-256 changed")
    spec = importlib.util.spec_from_file_location("frozen_compare_candidate_a_metadata", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("could not load compare_candidate_a_metadata.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def collect_runtime_environment() -> dict[str, Any]:
    environ = dict(os.environ)
    runtime: dict[str, Any] = {
        "cuda_available": False,
        "cudnn_version": None,
        "cuda_runtime_version": None,
        "environment": relevant_environment(environ),
        "environment_policy": "allowlist_without_secret_names",
        "gpu_count": 0,
        "gpus": [],
        "internet": offline_environment_state(environ),
        "platform": platform.platform(),
        "python_version": platform.python_version(),
        "pytorch_version": None,
        "system": platform.system(),
        "transformers_version": None,
    }
    try:
        import torch
    except Exception as exc:
        runtime["pytorch_import_error"] = exception_record(exc)
        return runtime
    runtime["pytorch_version"] = torch.__version__
    runtime["cuda_runtime_version"] = torch.version.cuda
    runtime["cuda_available"] = bool(torch.cuda.is_available())
    try:
        import importlib.metadata as importlib_metadata

        runtime["transformers_version"] = importlib_metadata.version("transformers")
    except Exception:
        runtime["transformers_version"] = None
    if runtime["cuda_available"]:
        runtime["gpu_count"] = int(torch.cuda.device_count())
        try:
            runtime["cudnn_version"] = torch.backends.cudnn.version()
        except Exception:
            runtime["cudnn_version"] = None
        for index in range(runtime["gpu_count"]):
            props = torch.cuda.get_device_properties(index)
            capability = torch.cuda.get_device_capability(index)
            runtime["gpus"].append(
                {
                    "compute_capability": list(capability) if capability else None,
                    "index": index,
                    "name": props.name,
                    "total_memory_bytes": int(props.total_memory),
                }
            )
    return runtime


def inventory_selected_model(path: Path, shards: list[str]) -> dict[str, Any]:
    listing = directory_listing(path)
    files = []
    total = 0
    for name in listing["files"]:
        file_path = path / name
        size = file_path.stat().st_size
        total += size
        record: dict[str, Any] = {"name": name, "size_bytes": size}
        if name in REQUIRED_MODEL_FILES or name in shards:
            record["sha256"] = sha256_file(file_path)
        files.append(record)
    return {
        "additional_files": [name for name in listing["files"] if name not in REQUIRED_MODEL_FILES and name not in shards],
        "discovery_method": "recursive search under the input root for the Candidate A load-bearing files and AWQ Qwen2 config identity",
        "file_count": len(listing["files"]),
        "files": files,
        "immediate_directories": listing["directories"],
        "path": str(path),
        "previously_observed_path_not_assumed": PREVIOUSLY_OBSERVED_MODEL_PATH,
        "shards": shards,
        "source": MODEL_SOURCE,
        "total_size_bytes": total,
    }


def explicit_eos(generation_eos: Any, tokenizer_eos: Any) -> Any:
    if isinstance(generation_eos, (list, tuple)):
        return [int(item) for item in generation_eos]
    if isinstance(generation_eos, int):
        return int(generation_eos)
    if tokenizer_eos is None:
        return None
    return int(tokenizer_eos)


def run_tokenizer_and_model(model_dir: Path) -> dict[str, Any]:
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    result: dict[str, Any] = {
        "generation": {"attempted": False, "succeeded": False},
        "gpu_placement_ok": False,
        "model_load": {"attempted": False, "succeeded": False},
        "tokenizer": {"attempted": True, "succeeded": False},
    }
    torch.manual_seed(QUALIFICATION_SEED)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(QUALIFICATION_SEED)
    try:
        tokenizer = AutoTokenizer.from_pretrained(model_dir, local_files_only=True, trust_remote_code=False)
    except Exception as exc:
        result["tokenizer"]["error"] = exception_record(exc)
        return result
    special_tokens = getattr(tokenizer, "all_special_tokens", [])
    result["tokenizer"].update(
        {
            "bos_token": getattr(tokenizer, "bos_token", None),
            "bos_token_id": getattr(tokenizer, "bos_token_id", None),
            "eos_token": getattr(tokenizer, "eos_token", None),
            "eos_token_id": getattr(tokenizer, "eos_token_id", None),
            "model_max_length": getattr(tokenizer, "model_max_length", None),
            "pad_token": getattr(tokenizer, "pad_token", None),
            "pad_token_id": getattr(tokenizer, "pad_token_id", None),
            "special_tokens": list(special_tokens) if isinstance(special_tokens, list) else [],
            "succeeded": True,
            "tokenizer_class": type(tokenizer).__name__,
            "vocab_size": int(getattr(tokenizer, "vocab_size", len(tokenizer))),
        }
    )
    if not torch.cuda.is_available() or torch.cuda.device_count() < 1:
        result["model_load"] = {"attempted": False, "error": {"message": "No CUDA device is available.", "type": "NoGpu"}, "succeeded": False}
        return result
    torch.cuda.empty_cache()
    torch.cuda.reset_peak_memory_stats()
    result["model_load"]["attempted"] = True
    started = time.perf_counter()
    try:
        model = AutoModelForCausalLM.from_pretrained(
            model_dir,
            device_map={"": 0},
            torch_dtype="auto",
            local_files_only=True,
            trust_remote_code=False,
            low_cpu_mem_usage=True,
        )
    except Exception as exc:
        result["model_load"]["error"] = exception_record(exc)
        result["model_load"]["succeeded"] = False
        return result
    if torch.cuda.is_available():
        torch.cuda.synchronize()
    result["model_load"]["load_seconds"] = time.perf_counter() - started
    model.eval()
    quant = getattr(model.config, "quantization_config", None)
    if hasattr(quant, "to_dict"):
        quant = quant.to_dict()
    parameter_devices = sorted({str(parameter.device.type) for parameter in model.parameters()})
    gpu_ok = bool(parameter_devices) and all(device == "cuda" for device in parameter_devices)
    quant_ok = not quantization_problems(
        {"architectures": list(getattr(model.config, "architectures", [])), "model_type": getattr(model.config, "model_type", None), "quantization_config": quant}
    )
    result["gpu_placement_ok"] = gpu_ok
    result["model_load"].update(
        {
            "architecture": list(getattr(model.config, "architectures", [])),
            "model_class": type(model).__name__,
            "model_type": getattr(model.config, "model_type", None),
            "parameter_device_types": parameter_devices,
            "peak_allocated_bytes": int(torch.cuda.max_memory_allocated()),
            "allocated_bytes": int(torch.cuda.memory_allocated()),
            "reserved_bytes": int(torch.cuda.memory_reserved()),
            "quantization_config": quant,
            "quantization_matches_expected": quant_ok,
            "succeeded": True,
        }
    )
    if type(model).__name__ != "Qwen2ForCausalLM":
        result["model_load"]["succeeded"] = False
        result["model_load"]["error"] = {"message": type(model).__name__, "type": "UnexpectedModelClass"}
        return result
    if not gpu_ok or not quant_ok:
        return result
    result["generation"]["attempted"] = True
    try:
        rendered = tokenizer.apply_chat_template(
            [{"role": "user", "content": TINY_USER_PROMPT}],
            tokenize=False,
            add_generation_prompt=True,
        )
        inputs = tokenizer([rendered], return_tensors="pt")
        input_device = next(model.parameters()).device
        inputs = inputs.to(input_device)
        prompt_ids = [int(token) for token in inputs["input_ids"][0].tolist()]
        pad_token_id = tokenizer.pad_token_id if tokenizer.pad_token_id is not None else tokenizer.eos_token_id
        generation_eos = getattr(getattr(model, "generation_config", None), "eos_token_id", None)
        eos_token_id = explicit_eos(generation_eos, tokenizer.eos_token_id)
        settings = {
            "do_sample": False,
            "eos_token_id": eos_token_id,
            "max_new_tokens": MAX_NEW_TOKENS,
            "num_beams": 1,
            "pad_token_id": None if pad_token_id is None else int(pad_token_id),
            "use_cache": True,
        }
        torch.manual_seed(QUALIFICATION_SEED)
        torch.cuda.manual_seed_all(QUALIFICATION_SEED)
        started = time.perf_counter()
        with torch.inference_mode():
            output_ids = model.generate(**inputs, **settings)
        torch.cuda.synchronize()
        elapsed = time.perf_counter() - started
        new_ids = [int(token) for token in output_ids[0, len(prompt_ids) :].tolist()]
        if not new_ids:
            raise RuntimeError("generation returned no new tokens")
        result["generation"].update(
            {
                "decoded_output": tokenizer.decode(new_ids, skip_special_tokens=True),
                "do_sample": False,
                "eos_token_id": eos_token_id,
                "generated_token_count": len(new_ids),
                "generated_token_ids": new_ids,
                "generated_token_ids_sha256": sha256_bytes(json.dumps(new_ids, separators=(",", ":")).encode("utf-8")),
                "generation_seconds": elapsed,
                "max_new_tokens": MAX_NEW_TOKENS,
                "pad_token_id": settings["pad_token_id"],
                "prompt": TINY_USER_PROMPT,
                "prompt_token_count": len(prompt_ids),
                "prompt_token_ids": prompt_ids,
                "succeeded": True,
            }
        )
    except Exception as exc:
        result["generation"]["error"] = exception_record(exc)
        result["generation"]["succeeded"] = False
    return result


def empty_decision() -> dict[str, Any]:
    return {
        "dataset": "missing",
        "generation_ok": None,
        "gpu_placement_ok": None,
        "identity": None,
        "quantization_ok": None,
        "model": "missing",
        "model_loaded": None,
        "tokenizer_loaded": None,
    }


def build_base_report(runtime: dict[str, Any]) -> dict[str, Any]:
    return {
        "artifact_id": ARTIFACT_ID,
        "artifact_manifest_sha256": FROZEN_MANIFEST_SHA256,
        "canonical_dataset_id": CANONICAL_DATASET_ID,
        "classification": "INCONCLUSIVE",
        "classification_reason": classification_reason("INCONCLUSIVE", None),
        "dataset": {},
        "decision_state": empty_decision(),
        "diagnostic": DIAGNOSTIC_NAME,
        "diagnostic_version": DIAGNOSTIC_VERSION,
        "generation": {"attempted": False, "succeeded": False},
        "metadata_comparison": {},
        "model": {},
        "model_load": {"attempted": False, "succeeded": False},
        "model_source": MODEL_SOURCE,
        "profile_id": PROFILE_ID,
        "profile_sha256": PROFILE_SHA256,
        "runtime": runtime,
        "stop_instruction": STOP_INSTRUCTION,
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "tokenizer": {"attempted": False, "succeeded": False},
        "upstream_revision": UPSTREAM_REVISION,
    }


def finalize(report: dict[str, Any], json_output: Path, markdown_output: Path) -> int:
    comparison = report.get("metadata_comparison") if isinstance(report.get("metadata_comparison"), dict) else None
    classification = qualification_classification(report["decision_state"])
    report["classification"] = classification
    report["classification_reason"] = classification_reason(classification, comparison)
    write_json(json_output, report)
    atomic_write(markdown_output, render_markdown(report).encode("utf-8"))
    print(classification)
    if classification in {"PASS", "PASS_WITH_KNOWN_METADATA_DISCREPANCY"}:
        return 0
    return 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Qualify the mounted Candidate A environment without running Stage A.")
    parser.add_argument("--input-root", type=Path, default=Path("/kaggle/input"))
    parser.add_argument("--json-output", type=Path, default=Path("/kaggle/working/candidate_a_environment_qualification.json"))
    parser.add_argument("--markdown-output", type=Path, default=Path("/kaggle/working/candidate_a_environment_qualification.md"))
    parser.add_argument("--observation-output", type=Path, default=Path("/kaggle/working/candidate_a_runtime_metadata_observation.json"))
    parser.add_argument("--offline-model-dir", type=Path)
    args = parser.parse_args(argv)
    report = build_base_report(collect_runtime_environment())
    dataset_discovery = discover_datasets(args.input_root)
    dataset_choice = select_dataset(dataset_discovery)
    report["dataset"] = {"discovery": dataset_discovery, "selection": dataset_choice}
    report["decision_state"]["dataset"] = dataset_choice["status"]
    if dataset_choice["status"] != "selected":
        return finalize(report, args.json_output, args.markdown_output)
    dataset_root = Path(dataset_choice["path"])
    file_report = dataset_file_report(dataset_root)
    report["dataset"]["files"] = file_report
    report["dataset"]["path"] = str(dataset_root)
    if not all(item["sha256_matches_published_bundle"] for item in file_report):
        report["decision_state"]["dataset"] = "hash_mismatch"
        return finalize(report, args.json_output, args.markdown_output)
    model_discovery = discover_models(args.input_root)
    model_choice = select_model(model_discovery)
    report["model"] = {"discovery": {"accepted_count": len(model_discovery["accepted"]), "rejected_identity": model_discovery["rejected_identity"]}, "selection": model_choice}
    report["decision_state"]["model"] = model_choice["status"]
    if model_choice["status"] != "selected":
        return finalize(report, args.json_output, args.markdown_output)
    model_dir = Path(model_choice["path"])
    if output_is_protected(args.observation_output, [dataset_root, model_dir]) or output_is_protected(args.json_output, [dataset_root, model_dir]):
        report["decision_state"]["identity"] = "INSUFFICIENT_EVIDENCE"
        report["metadata_comparison"] = {"error": "refusing to write qualification output inside the dataset or model directory"}
        return finalize(report, args.json_output, args.markdown_output)
    inventory = inventory_selected_model(model_dir, list(model_choice["shards"]))
    report["model"].update(inventory)
    profile = json.loads((dataset_root / "candidate-a-profile.json").read_text(encoding="utf-8"))
    artifact = json.loads((dataset_root / "candidate-a-artifact.json").read_text(encoding="utf-8"))
    expectations = {
        item["path"]: item["sha256"]
        for item in artifact.get("portable_load_bearing_files", [])
        if isinstance(item, dict) and isinstance(item.get("path"), str) and isinstance(item.get("sha256"), str)
    }
    if artifact.get("artifact_manifest_sha256") != FROZEN_MANIFEST_SHA256 or expectations != FROZEN_PORTABLE_SHA256:
        report["decision_state"]["identity"] = "INSUFFICIENT_EVIDENCE"
        report["metadata_comparison"] = {"identity": "INSUFFICIENT_EVIDENCE", "error": "mounted artifact manifest does not match the frozen manifest"}
        return finalize(report, args.json_output, args.markdown_output)
    if profile.get("profile_id") != PROFILE_ID:
        report["decision_state"]["identity"] = "INSUFFICIENT_EVIDENCE"
        report["metadata_comparison"] = {"identity": "INSUFFICIENT_EVIDENCE", "error": "mounted profile id does not match the frozen profile"}
        return finalize(report, args.json_output, args.markdown_output)
    comparison = compare_portable_files(model_dir, expectations)
    report["metadata_comparison"] = comparison
    report["decision_state"]["identity"] = comparison["identity"]
    if comparison["identity"] not in {"EXACT_MATCH", "KNOWN_METADATA_DISCREPANCY"}:
        return finalize(report, args.json_output, args.markdown_output)
    try:
        compare_module = load_frozen_compare_module(dataset_root / "compare_candidate_a_metadata.py")
        observation = compare_module.emit_observation(model_dir, MODEL_SOURCE, args.observation_output, None)
        observation_errors = validate_runtime_observation(observation)
        if observation_errors:
            raise RuntimeError("; ".join(observation_errors))
        observed_files, _payload = compare_module.read_observation(args.observation_output)
        offline_files = {name: None for name in KNOWN_METADATA_FILES}
        if args.offline_model_dir is not None:
            for name in KNOWN_METADATA_FILES:
                source = args.offline_model_dir / name
                offline_files[name] = source.read_bytes() if source.is_file() else None
        semantic = compare_module.compare(offline_files, observed_files, profile)
        report["metadata_comparison"]["runtime_observation"] = {
            "errors": observation_errors,
            "note": "Hash comparison against the frozen manifest classifies identity. Semantic field comparison runs only when frozen offline file bytes are supplied.",
            "path": str(args.observation_output),
            "semantic_available": args.offline_model_dir is not None,
            "semantic_disposition": semantic.get("disposition"),
            "semantic_reason": semantic.get("disposition_reason"),
        }
    except Exception as exc:
        report["metadata_comparison"]["runtime_observation"] = {"error": exception_record(exc)}
        report["decision_state"]["identity"] = "INSUFFICIENT_EVIDENCE"
        return finalize(report, args.json_output, args.markdown_output)
    execution = run_tokenizer_and_model(model_dir)
    report["tokenizer"] = execution["tokenizer"]
    report["model_load"] = execution["model_load"]
    report["generation"] = execution["generation"]
    report["decision_state"]["tokenizer_loaded"] = bool(execution["tokenizer"].get("succeeded"))
    report["decision_state"]["model_loaded"] = bool(execution["model_load"].get("succeeded"))
    report["decision_state"]["gpu_placement_ok"] = bool(execution["gpu_placement_ok"])
    if execution["model_load"].get("succeeded"):
        report["decision_state"]["quantization_ok"] = bool(execution["model_load"].get("quantization_matches_expected"))
    report["decision_state"]["generation_ok"] = bool(execution["generation"].get("succeeded"))
    return finalize(report, args.json_output, args.markdown_output)


if __name__ == "__main__":
    sys.exit(main())
