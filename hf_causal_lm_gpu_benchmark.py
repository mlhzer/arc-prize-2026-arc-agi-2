#!/usr/bin/env python3
"""
Decision-grade Stage-A GPU infrastructure measurement for one local causal LM.

A PASS means only that the frozen artifact and inference profile loaded and
produced identical greedy token IDs for the fixed non-ARC prompt. It does not
measure ARC solving, full-solver runtime, or prize eligibility.

HF offline environment flags are set before Transformers import. They do not
prove network isolation. Kaggle Stage A isolation is internet OFF on the host.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import statistics
import subprocess
import sys
import tempfile
import time
import uuid
from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any, NoReturn

# Must be set before importing Hugging Face libraries. These flags are not
# proof of network isolation.
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["HF_DATASETS_OFFLINE"] = "1"
os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
os.environ["TOKENIZERS_PARALLELISM"] = "false"
os.environ["DO_NOT_TRACK"] = "1"

BENCHMARK_VERSION = "stage-a-infrastructure-v1"
BENCHMARK_SCHEMA_VERSION = 5

SYSTEM_PROMPT = "You are a precise technical assistant. Answer in one sentence."
TEST_PROMPT = "What does a SHA-256 checksum identify about a file?"


FAILURE_JSON_OUTPUT: Path | None = None
FAILURE_CONTEXT: dict[str, Any] = {}


def canonical_json(value: Any) -> bytes:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{path.name}.",
        suffix=".partial",
        dir=path.parent,
    )
    temporary = Path(temporary_name)
    data = (json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise


def is_inside(child: Path, parent: Path) -> bool:
    try:
        child.resolve().relative_to(parent.resolve())
    except ValueError:
        return False
    return True


def effective_eos_token_ids(generation_eos: Any, tokenizer_eos: Any) -> Any:
    """Keep a model multi-EOS list. Do not replace it with one tokenizer id."""

    if generation_eos is not None:
        return generation_eos
    return tokenizer_eos


def enforce_profile(profile: dict[str, Any], requested: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if profile.get("profile_id") != requested["profile_id"]:
        errors.append("profile_id does not match the frozen profile")
    if profile.get("trust_remote_code") is not False or requested["trust_remote_code"]:
        errors.append("trust_remote_code must be false")
    generation = profile.get("generation")
    if not isinstance(generation, dict) or generation.get("do_sample") is not False:
        errors.append("profile generation must be greedy")
    elif generation.get("num_beams") != 1:
        errors.append("profile num_beams must be 1")
    for field in ("max_new_tokens", "warmup_runs", "measure_runs", "seed"):
        if profile.get(field) != requested[field]:
            errors.append(f"{field} does not match the frozen profile")
    if type(profile.get("measure_runs")) is not int or profile["measure_runs"] < 2:
        errors.append("decision-grade determinism requires at least 2 measured runs")
    if type(profile.get("seed")) is not int:
        errors.append("profile seed must be an integer")
    if profile.get("local_files_only") is not False and profile.get("local_files_only") is not True:
        errors.append("profile must declare local_files_only")
    if profile.get("local_files_only") is not True:
        errors.append("local_files_only must be true")
    return errors


def portable_manifest_sha256(files: list[dict[str, Any]]) -> str:
    payload = {
        "files": sorted(files, key=lambda item: item["path"]),
        "scope": "portable-load-bearing-v1",
    }
    return hashlib.sha256(canonical_json(payload)).hexdigest()


def compare_artifact_manifest(model_dir: Path, manifest: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    files = manifest.get("portable_load_bearing_files")
    if not isinstance(files, list) or not files:
        return ["artifact manifest has no portable file list"]
    recomputed = []
    for item in files:
        path = model_dir / item["path"]
        if not path.is_file() or path.is_symlink():
            errors.append(f"manifest file missing: {item['path']}")
            continue
        hasher = hashlib.sha256()
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(8 * 1024 * 1024), b""):
                hasher.update(chunk)
        digest_hex = hasher.hexdigest()
        size = path.stat().st_size
        if digest_hex != item["sha256"] or size != item["size_bytes"]:
            errors.append(f"manifest mismatch: {item['path']}")
        recomputed.append({"path": item["path"], "size_bytes": size, "sha256": digest_hex})
    if not errors and portable_manifest_sha256(recomputed) != manifest.get("artifact_manifest_sha256"):
        errors.append("artifact manifest SHA-256 does not match recomputed files")
    return errors


def fail(message: str, category: str = "generation_failure") -> NoReturn:
    print(f"\nFAIL: {message}", file=sys.stderr)
    if FAILURE_JSON_OUTPUT is not None:
        try:
            payload = {
                "benchmark_schema_version": BENCHMARK_SCHEMA_VERSION,
                "benchmark_version": BENCHMARK_VERSION,
                "benchmark_name": "hf_causal_lm_gpu_benchmark",
                "status": "FAIL",
                "failure_category": category,
                "created_utc": datetime.now(timezone.utc).isoformat(),
                "failure_reason": message,
                "pass_means": "stage_a_infrastructure_workload_only",
                **FAILURE_CONTEXT,
            }
            atomic_write_json(FAILURE_JSON_OUTPUT, payload)
        except Exception:
            pass
    raise SystemExit(1)


def warn(message: str) -> None:
    print(f"\nWARNING: {message}", file=sys.stderr)


def gib(value: int | float) -> str:
    return f"{value / (1024 ** 3):.2f} GiB"


def package_version(name: str) -> str:
    try:
        return version(name)
    except PackageNotFoundError:
        return "not installed"
    except Exception:
        return "unknown"


def read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        fail(f"Could not read {path}: {exc}")
    if not isinstance(value, dict):
        fail(f"Expected JSON object in {path}")
    return value


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while True:
            chunk = handle.read(8 * 1024 * 1024)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def validate_model_dir(path: Path) -> tuple[dict[str, Any], list[Path], int, int | None]:
    if not path.is_dir():
        fail(f"Model directory not found: {path}")

    config_path = path / "config.json"
    if not config_path.is_file():
        fail(f"Missing config.json in {path}")

    config = read_json(config_path)

    index_path = path / "model.safetensors.index.json"
    declared_size: int | None = None

    if index_path.is_file():
        index = read_json(index_path)
        weight_map = index.get("weight_map")
        if not isinstance(weight_map, dict) or not weight_map:
            fail("model.safetensors.index.json has no usable weight_map")
        weight_files = [path / name for name in sorted({str(v) for v in weight_map.values()})]
        missing = [item.name for item in weight_files if not item.is_file()]
        if missing:
            fail("Missing referenced weight shard(s): " + ", ".join(missing))
        metadata = index.get("metadata")
        if isinstance(metadata, dict) and isinstance(metadata.get("total_size"), int):
            declared_size = metadata["total_size"]
    else:
        weight_files = sorted(path.glob("*.safetensors"))
        if not weight_files:
            fail("No safetensors model weights were found")

    physical_bytes = sum(item.stat().st_size for item in weight_files)
    return config, weight_files, physical_bytes, declared_size


def optional_nvidia_driver() -> str:
    try:
        result = subprocess.run(
            [
                "nvidia-smi",
                "--query-gpu=driver_version",
                "--format=csv,noheader",
            ],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        values = sorted({line.strip() for line in result.stdout.splitlines() if line.strip()})
        return ",".join(values) if values else "unknown"
    except Exception:
        return "unknown"




def process_memory_snapshot() -> dict[str, int | None]:
    """Best-effort Linux process RSS/HWM telemetry without adding dependencies."""
    result: dict[str, int | None] = {"rss_kib": None, "hwm_kib": None}
    status = Path("/proc/self/status")
    if not status.is_file():
        return result
    try:
        for line in status.read_text(encoding="utf-8").splitlines():
            if line.startswith("VmRSS:"):
                result["rss_kib"] = int(line.split()[1])
            elif line.startswith("VmHWM:"):
                result["hwm_kib"] = int(line.split()[1])
    except Exception:
        pass
    return result


def nvidia_identity() -> list[dict[str, Any]]:
    """Best-effort GPU UUID/PCI/name/driver identity."""
    try:
        proc = subprocess.run(
            [
                "nvidia-smi",
                "--query-gpu=index,uuid,pci.bus_id,name,driver_version",
                "--format=csv,noheader",
            ],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        rows: list[dict[str, Any]] = []
        for line in proc.stdout.splitlines():
            parts = [x.strip() for x in line.split(",", 4)]
            if len(parts) == 5:
                rows.append(
                    {
                        "index": int(parts[0]),
                        "uuid": parts[1],
                        "pci_bus_id": parts[2],
                        "name": parts[3],
                        "driver_version": parts[4],
                    }
                )
        return rows
    except Exception:
        return []


def process_gpu_memory_mib() -> list[dict[str, Any]]:
    """Best-effort nvidia-smi memory for the current process."""
    try:
        proc = subprocess.run(
            [
                "nvidia-smi",
                "--query-compute-apps=pid,gpu_uuid,used_gpu_memory",
                "--format=csv,noheader,nounits",
            ],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        current_pid = os.getpid()
        rows: list[dict[str, Any]] = []
        for line in proc.stdout.splitlines():
            parts = [x.strip() for x in line.split(",", 2)]
            if len(parts) == 3 and parts[0].isdigit() and int(parts[0]) == current_pid:
                try:
                    used = float(parts[2])
                except ValueError:
                    used = None
                rows.append(
                    {
                        "pid": current_pid,
                        "gpu_uuid": parts[1],
                        "used_gpu_memory_mib": used,
                    }
                )
        return rows
    except Exception:
        return []


def git_state(start: Path) -> dict[str, Any]:
    """Best-effort local provenance. Absence of Git is not a benchmark failure."""
    try:
        commit = subprocess.run(
            ["git", "-C", str(start), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        if commit.returncode != 0:
            return {"commit": None, "dirty": None}

        status = subprocess.run(
            ["git", "-C", str(start), "status", "--porcelain"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        return {
            "commit": commit.stdout.strip() or None,
            "dirty": bool(status.stdout.strip()) if status.returncode == 0 else None,
        }
    except Exception:
        return {"commit": None, "dirty": None}


def require_torch() -> Any:
    global torch
    try:
        import torch as imported_torch
    except Exception as exc:
        fail(f"PyTorch is unavailable: {exc}", "dependency_missing")
    torch = imported_torch
    return torch


def sync_cuda() -> None:
    for index in range(torch.cuda.device_count()):
        torch.cuda.synchronize(index)


def reset_cuda_peaks() -> None:
    for index in range(torch.cuda.device_count()):
        torch.cuda.reset_peak_memory_stats(index)


def gpu_snapshot() -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    for index in range(torch.cuda.device_count()):
        props = torch.cuda.get_device_properties(index)
        major, minor = torch.cuda.get_device_capability(index)
        result.append(
            {
                "index": index,
                "name": props.name,
                "compute_capability": f"{major}.{minor}",
                "total_bytes": int(props.total_memory),
                "allocated_bytes": int(torch.cuda.memory_allocated(index)),
                "reserved_bytes": int(torch.cuda.memory_reserved(index)),
                "peak_allocated_bytes": int(torch.cuda.max_memory_allocated(index)),
            }
        )
    return result


def print_gpu_snapshot(title: str) -> None:
    print(f"\n{title}")
    for item in gpu_snapshot():
        print(
            f"  GPU {item['index']}: {item['name']} | "
            f"CC {item['compute_capability']} | "
            f"total {gib(item['total_bytes'])} | "
            f"allocated {gib(item['allocated_bytes'])} | "
            f"reserved {gib(item['reserved_bytes'])} | "
            f"peak {gib(item['peak_allocated_bytes'])}"
        )


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Stage-A GPU infrastructure measurement bound to a frozen artifact "
            "manifest and inference profile."
        )
    )
    parser.add_argument("--model-dir", required=True)
    parser.add_argument("--artifact-manifest", required=True)
    parser.add_argument("--profile", required=True)
    parser.add_argument("--profile-id", required=True)
    parser.add_argument("--run-id")
    parser.add_argument("--expected-quantization")
    parser.add_argument("--max-new-tokens", type=int, default=120)
    parser.add_argument("--warmup-runs", type=int, default=1)
    parser.add_argument("--measure-runs", type=int, default=3)
    parser.add_argument(
        "--placement",
        choices=("single", "auto"),
        default="single",
        help="'single' tests one-GPU fit; 'auto' allows Transformers/Accelerate placement.",
    )
    parser.add_argument(
        "--trust-remote-code",
        action="store_true",
        help="Explicit opt-in only for a profile that was reviewed and requires it.",
    )
    parser.add_argument("--json-output")
    args = parser.parse_args()

    global FAILURE_JSON_OUTPUT, FAILURE_CONTEXT
    FAILURE_JSON_OUTPUT = (
        Path(args.json_output).expanduser().resolve() if args.json_output else None
    )
    FAILURE_CONTEXT = {
        "run_id": args.run_id,
        "profile_id": args.profile_id,
        "model_dir_input": args.model_dir,
        "placement_policy": args.placement,
        "trust_remote_code": args.trust_remote_code,
        "benchmark_source_sha256": sha256_file(Path(__file__).resolve()),
        "system_prompt_sha256": hashlib.sha256(SYSTEM_PROMPT.encode("utf-8")).hexdigest(),
        "test_prompt_sha256": hashlib.sha256(TEST_PROMPT.encode("utf-8")).hexdigest(),
        "argv": sys.argv[1:],
    }

    if args.run_id is None:
        args.run_id = f"stage-a-{uuid.uuid4().hex}"
    if args.max_new_tokens <= 0:
        fail("--max-new-tokens must be positive", "profile_mismatch")
    if args.warmup_runs < 0:
        fail("--warmup-runs must be >= 0", "profile_mismatch")
    if args.measure_runs < 2:
        fail("decision-grade determinism requires at least 2 measured runs", "profile_mismatch")
    model_dir = Path(args.model_dir).expanduser().resolve()
    if FAILURE_JSON_OUTPUT is not None and is_inside(FAILURE_JSON_OUTPUT, model_dir):
        fail("refusing to write the benchmark record inside the model package", "profile_mismatch")
    if FAILURE_JSON_OUTPUT is not None:
        atomic_write_json(
            FAILURE_JSON_OUTPUT,
            {
                "benchmark_schema_version": BENCHMARK_SCHEMA_VERSION,
                "benchmark_version": BENCHMARK_VERSION,
                "status": "RUNNING",
                "run_id": args.run_id,
                "created_utc": datetime.now(timezone.utc).isoformat(),
            },
        )
    try:
        profile = json.loads(Path(args.profile).read_text(encoding="utf-8"))
        manifest = json.loads(Path(args.artifact_manifest).read_text(encoding="utf-8"))
    except Exception as exc:
        fail(f"could not read artifact manifest or profile: {exc}", "artifact_mismatch")
    profile_errors = enforce_profile(
        profile,
        {
            "profile_id": args.profile_id,
            "trust_remote_code": args.trust_remote_code,
            "max_new_tokens": args.max_new_tokens,
            "warmup_runs": args.warmup_runs,
            "measure_runs": args.measure_runs,
            "seed": profile.get("seed"),
        },
    )
    seed = profile.get("seed")
    prompt = profile.get("prompt") if isinstance(profile.get("prompt"), dict) else {}
    if prompt.get("system") != SYSTEM_PROMPT or prompt.get("user") != TEST_PROMPT:
        profile_errors.append("profile prompt does not match the frozen benchmark prompt")
    if profile_errors:
        fail("; ".join(profile_errors), "profile_mismatch")
    if profile.get("artifact_manifest_sha256") != manifest.get("artifact_manifest_sha256"):
        fail("profile artifact hash does not match the artifact manifest", "artifact_mismatch")
    manifest_errors = compare_artifact_manifest(model_dir, manifest)
    if manifest_errors:
        fail("; ".join(manifest_errors), "artifact_mismatch")
    require_torch()
    if not torch.cuda.is_available():
        fail("CUDA is unavailable. Run this benchmark on an NVIDIA CUDA host.", "cuda_unavailable")
    if args.placement == "single" and not nvidia_identity():
        fail("nvidia-smi did not report the selected GPU.", "telemetry_failure")

    model_dir = Path(args.model_dir).expanduser().resolve()
    config, weight_files, physical_bytes, declared_size = validate_model_dir(model_dir)

    quant = config.get("quantization_config")
    quant_method = quant.get("quant_method") if isinstance(quant, dict) else None
    quant_bits = quant.get("bits") if isinstance(quant, dict) else None

    expected_quantization = profile.get("quantization_method")
    if args.expected_quantization and args.expected_quantization != expected_quantization:
        fail("CLI quantization does not match the frozen profile", "profile_mismatch")
    if quant_method != expected_quantization:
        fail(
            f"Expected quantization {expected_quantization!r}; config reports {quant_method!r}",
            "artifact_mismatch",
        )

    fingerprint_files = [
        model_dir / "config.json",
        model_dir / "generation_config.json",
        model_dir / "tokenizer_config.json",
        model_dir / "tokenizer.json",
        model_dir / "special_tokens_map.json",
        model_dir / "model.safetensors.index.json",
        model_dir / "LICENSE",
        model_dir / "README.md",
    ]
    artifact_fingerprints = {
        item.name: sha256_file(item)
        for item in fingerprint_files
        if item.is_file()
    }

    print("=" * 80)
    print("HF CAUSAL-LM OFFLINE NVIDIA GPU BENCHMARK")
    print("=" * 80)
    print(f"Profile ID:           {args.profile_id}")
    print(f"Model directory:      {model_dir}")
    print(f"Model type:           {config.get('model_type', 'unknown')}")
    print(f"Architectures:        {config.get('architectures', ['unknown'])}")
    print(
        f"Quantization:         {quant_method or 'not declared'} "
        f"({quant_bits if quant_bits is not None else 'unknown'}-bit)"
    )
    print(f"Weight files:         {len(weight_files)} ({gib(physical_bytes)})")
    if declared_size is not None:
        print(f"Declared tensor size: {gib(declared_size)}")

    print(f"Python:               {platform.python_version()}")
    print(f"Platform:             {platform.platform()}")
    print(f"PyTorch:              {torch.__version__}")
    print(f"PyTorch CUDA runtime: {torch.version.cuda or 'not available'}")
    print(f"NVIDIA driver:        {optional_nvidia_driver()}")
    print(f"Transformers:         {package_version('transformers')}")
    print(f"Accelerate:           {package_version('accelerate')}")
    print(f"Tokenizers:           {package_version('tokenizers')}")
    print(f"Safetensors:          {package_version('safetensors')}")
    print(
        f"AutoAWQ:              {package_version('autoawq')} "
        "(informational only)"
    )
    print(f"CUDA devices:         {torch.cuda.device_count()}")
    print(f"Placement policy:     {args.placement}")
    print(f"trust_remote_code:    {args.trust_remote_code}")
    print("Offline mode:         enabled")

    initial_gpu = gpu_snapshot()
    print_gpu_snapshot("Initial GPU state:")

    torch.manual_seed(int(seed))
    torch.cuda.manual_seed_all(int(seed))

    try:
        from transformers import AutoModelForCausalLM, AutoTokenizer
    except Exception as exc:
        fail(f"Could not import Transformers model classes: {exc}", "dependency_missing")

    tokenizer_start = time.perf_counter()
    try:
        tokenizer = AutoTokenizer.from_pretrained(
            model_dir,
            local_files_only=True,
            trust_remote_code=args.trust_remote_code,
        )
    except Exception as exc:
        category = "oom" if "out of memory" in str(exc).lower() else "load_failure"
        fail(f"Tokenizer loading failed: {exc}", category)
    tokenizer_load_s = time.perf_counter() - tokenizer_start

    torch.cuda.empty_cache()
    reset_cuda_peaks()

    device_map: Any = {"": 0} if args.placement == "single" else "auto"

    model_start = time.perf_counter()
    try:
        model = AutoModelForCausalLM.from_pretrained(
            model_dir,
            device_map=device_map,
            torch_dtype="auto",
            local_files_only=True,
            trust_remote_code=args.trust_remote_code,
            low_cpu_mem_usage=True,
        )
    except Exception as exc:
        category = "oom" if "out of memory" in str(exc).lower() else "load_failure"
        fail(f"Model loading failed: {exc}", category)

    sync_cuda()
    model_load_s = time.perf_counter() - model_start
    model.eval()

    print(f"\nTokenizer load:       {tokenizer_load_s:.2f} s")
    print(f"Model load:           {model_load_s:.2f} s")
    post_load_gpu = gpu_snapshot()
    print_gpu_snapshot("GPU state after model load:")

    hf_device_map = getattr(model, "hf_device_map", None)
    placements: list[str] = []
    if isinstance(hf_device_map, dict):
        placements = sorted({str(value) for value in hf_device_map.values()})
        print(f"Model placement:      {', '.join(placements)}")
        if any(value in {"cpu", "disk", "meta"} for value in placements):
            fail("CPU/disk/meta offload is active.", "unexpected_offload")
    if args.placement == "single":
        buffer_types = sorted({str(buffer.device.type) for buffer in model.buffers()})
        if any(device_type != "cuda" for device_type in buffer_types):
            fail("Single-GPU benchmark found non-CUDA buffers.", "unexpected_offload")
        for module in model.modules():
            if getattr(module, "_hf_hook", None) is not None:
                fail("Single-GPU benchmark found an offload hook.", "unexpected_offload")

    try:
        input_device = model.get_input_embeddings().weight.device
    except Exception:
        input_device = next(model.parameters()).device

    parameter_device_types = sorted({str(p.device.type) for p in model.parameters()})
    if args.placement == "single" and any(d != "cuda" for d in parameter_device_types):
        fail(
            "Single-GPU benchmark found non-CUDA model parameters: "
            + ", ".join(parameter_device_types),
            "unexpected_offload",
        )

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": TEST_PROMPT},
    ]

    try:
        rendered = tokenizer.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=True,
        )
    except Exception as exc:
        fail(
            "Chat-template rendering failed. This checkpoint may need a "
            f"profile-specific prompt renderer: {exc}"
        )

    model_inputs = tokenizer([rendered], return_tensors="pt").to(input_device)
    prompt_tokens = int(model_inputs["input_ids"].shape[1])
    print(f"Prompt tokens:        {prompt_tokens}")

    pad_token_id = tokenizer.pad_token_id
    if pad_token_id is None:
        pad_token_id = tokenizer.eos_token_id
    generation_eos = None
    if getattr(model, "generation_config", None) is not None:
        generation_eos = model.generation_config.eos_token_id
    eos_token_id = effective_eos_token_ids(generation_eos, tokenizer.eos_token_id)
    if isinstance(eos_token_id, list):
        eos_for_json = [int(item) for item in eos_token_id]
    elif eos_token_id is None:
        eos_for_json = None
    else:
        eos_for_json = int(eos_token_id)
    generation_settings = {
        "do_sample": False,
        "eos_token_id": eos_for_json,
        "max_new_tokens": args.max_new_tokens,
        "num_beams": 1,
        "pad_token_id": pad_token_id,
        "use_cache": True,
    }
    input_token_sha256 = hashlib.sha256(
        canonical_json(model_inputs["input_ids"].detach().cpu().tolist())
    ).hexdigest()
    rendered_prompt_sha256 = hashlib.sha256(rendered.encode("utf-8")).hexdigest()

    def generate_once() -> tuple[torch.Tensor, str, int, float]:
        sync_cuda()
        start = time.perf_counter()

        with torch.inference_mode():
            output_ids = model.generate(
                **model_inputs,
                **generation_settings,
            )

        sync_cuda()
        elapsed = time.perf_counter() - start

        new_ids = output_ids[:, prompt_tokens:]
        token_count = int(new_ids.shape[1])
        decoded = tokenizer.batch_decode(
            new_ids,
            skip_special_tokens=True,
        )[0].strip()

        return new_ids.cpu(), decoded, token_count, elapsed

    print(f"\nWarm-up runs:         {args.warmup_runs}")
    for index in range(args.warmup_runs):
        _, response, _, elapsed = generate_once()
        if not response:
            fail(f"Warm-up run {index + 1} returned empty output")
        print(f"  warm-up {index + 1}: {elapsed:.3f} s")

    reset_cuda_peaks()

    durations: list[float] = []
    throughputs: list[float] = []
    measured_runs: list[dict[str, Any]] = []
    reference_ids: torch.Tensor | None = None
    first_response = ""
    first_output_tokens = 0
    deterministic = True

    print(f"\nMeasured runs:        {args.measure_runs}")
    for index in range(args.measure_runs):
        ids, response, token_count, elapsed = generate_once()
        if not response:
            fail(f"Measured run {index + 1} returned empty output")

        if reference_ids is None:
            reference_ids = ids
            first_response = response
            first_output_tokens = token_count
        elif not torch.equal(reference_ids, ids):
            deterministic = False

        output_tps = token_count / elapsed if elapsed > 0 else 0.0
        durations.append(elapsed)
        throughputs.append(output_tps)
        output_hash = hashlib.sha256(json.dumps(ids.tolist(), separators=(",", ":")).encode("utf-8")).hexdigest()
        measured_runs.append(
            {
                "run_index": index + 1,
                "output_tokens": token_count,
                "elapsed_seconds": elapsed,
                "end_to_end_output_tokens_per_second": output_tps,
                "output_token_sha256": output_hash,
                "text_sha256": hashlib.sha256(response.encode("utf-8")).hexdigest(),
                "stop_reason": (
                    "eos"
                    if tokenizer.eos_token_id is not None
                    and token_count > 0
                    and int(ids[0, -1].item()) == int(tokenizer.eos_token_id)
                    else "max_new_tokens_or_other"
                ),
            }
        )

        print(
            f"  run {index + 1}: {token_count} output tokens | "
            f"{elapsed:.3f} s | {output_tps:.2f} output tok/s"
        )

    median_duration = statistics.median(durations)
    median_tps = statistics.median(throughputs)
    final_gpu = gpu_snapshot()

    print(f"\nMedian generation:    {median_duration:.3f} s")
    print(f"Median end-to-end rate: {median_tps:.2f} output tok/s (timer includes prefill)")
    print(f"Deterministic reruns: {'PASS' if deterministic else 'FAIL'}")
    print_gpu_snapshot("Measured-generation peak GPU state:")

    print("\nModel response:")
    print("-" * 80)
    print(first_response)
    print("-" * 80)

    if not deterministic:
        FAILURE_CONTEXT["measured_runs"] = measured_runs
        fail("Measured greedy repetitions produced different token outputs.", "nondeterministic_output")

    repository_state = git_state(Path(__file__).resolve().parent)
    benchmark_source_sha256 = sha256_file(Path(__file__).resolve())
    system_prompt_sha256 = hashlib.sha256(SYSTEM_PROMPT.encode("utf-8")).hexdigest()
    test_prompt_sha256 = hashlib.sha256(TEST_PROMPT.encode("utf-8")).hexdigest()

    summary = {
        "benchmark_schema_version": BENCHMARK_SCHEMA_VERSION,
        "benchmark_version": BENCHMARK_VERSION,
        "benchmark_name": "hf_causal_lm_gpu_benchmark",
        "status": "PASS",
        "benchmark_source_sha256": benchmark_source_sha256,
        "system_prompt_sha256": system_prompt_sha256,
        "test_prompt_sha256": test_prompt_sha256,
        "argv": sys.argv[1:],
        "run_id": args.run_id,
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "git_commit": repository_state["commit"],
        "git_dirty": repository_state["dirty"],
        "profile_id": args.profile_id,
        "model_dir_input": args.model_dir,
        "model_dir_name": model_dir.name,
        "artifact_fingerprints": artifact_fingerprints,
        "model_type": config.get("model_type"),
        "architectures": config.get("architectures"),
        "quantization_method": quant_method,
        "quantization_bits": quant_bits,
        "physical_weight_bytes": physical_bytes,
        "declared_tensor_bytes": declared_size,
        "python": platform.python_version(),
        "platform": platform.platform(),
        "torch": torch.__version__,
        "torch_cuda_runtime": torch.version.cuda,
        "nvidia_driver": optional_nvidia_driver(),
        "transformers": package_version("transformers"),
        "accelerate": package_version("accelerate"),
        "tokenizers": package_version("tokenizers"),
        "safetensors": package_version("safetensors"),
        "autoawq": package_version("autoawq"),
        "gpu_count": torch.cuda.device_count(),
        "gpu_identity": nvidia_identity(),
        "visible_cuda_devices_env": os.environ.get("CUDA_VISIBLE_DEVICES"),
        "process_memory": process_memory_snapshot(),
        "process_gpu_memory": process_gpu_memory_mib(),
        "placement_policy": args.placement,
        "resolved_placements": placements,
        "parameter_device_types": parameter_device_types,
        "trust_remote_code": args.trust_remote_code,
        "seed": int(seed),
        "generation_settings": generation_settings,
        "rendered_prompt_sha256": rendered_prompt_sha256,
        "input_token_sha256": input_token_sha256,
        "artifact_manifest_sha256": manifest.get("artifact_manifest_sha256"),
        "profile_sha256": hashlib.sha256(Path(args.profile).read_bytes()).hexdigest(),
        "offline_flags_are_not_network_isolation": True,
        "max_new_tokens": args.max_new_tokens,
        "warmup_runs": args.warmup_runs,
        "measure_runs": args.measure_runs,
        "tokenizer_load_seconds": tokenizer_load_s,
        "model_load_seconds": model_load_s,
        "prompt_tokens": prompt_tokens,
        "output_tokens": first_output_tokens,
        "median_generation_seconds": median_duration,
        "median_end_to_end_output_tokens_per_second": median_tps,
        "throughput_timer_includes_prefill": True,
        "deterministic": deterministic,
        "measured_runs": measured_runs,
        "gpu_snapshots": {
            "initial": initial_gpu,
            "post_load": post_load_gpu,
            "measured_generation_peak": final_gpu,
        },
    }

    FAILURE_CONTEXT.update(
        {
            "git_commit": repository_state["commit"],
            "git_dirty": repository_state["dirty"],
            "artifact_fingerprints": artifact_fingerprints,
            "measured_runs": measured_runs,
        }
    )

    if args.json_output:
        atomic_write_json(Path(args.json_output).expanduser().resolve(), summary)
        print(f"JSON summary:         {args.json_output}")

    print("\nRESULT: PASS — Stage-A infrastructure workload completed.")
    print("ARC solving quality:             NOT TESTED.")
    print("End-to-end competition runtime:  NOT TESTED.")
    print("Prize eligibility:               NOT ESTABLISHED.")
    print("Network isolation:               NOT PROVEN by process environment flags.")
    print("=" * 80)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nInterrupted by user.", file=sys.stderr)
        raise SystemExit(130)
