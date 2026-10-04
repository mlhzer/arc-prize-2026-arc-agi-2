#!/usr/bin/env python3
"""
Pre-hardening offline NVIDIA GPU infrastructure measurement for a local
Hugging Face causal LM.

Compatibility envelope:
- local/offline model package;
- loadable through AutoTokenizer + AutoModelForCausalLM;
- NVIDIA CUDA execution.

This utility is deliberately model-family scoped, not a universal model loader.
It measures infrastructure behavior only. It does not measure ARC solving
quality, competition runtime, package acceptance, or legal eligibility.

Output is not decision-grade evidence until the Phase-0-required hardening
gate is completed.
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
import time
from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any, NoReturn

# Must be set before importing Hugging Face libraries.
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["HF_DATASETS_OFFLINE"] = "1"
os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
os.environ["TOKENIZERS_PARALLELISM"] = "false"
os.environ["DO_NOT_TRACK"] = "1"

import torch


SYSTEM_PROMPT = (
    "You are a precise program-synthesis assistant. "
    "Answer concisely and technically."
)

TEST_PROMPT = (
    "You are given an ARC-style spatial transformation task.\n"
    "Describe, in one concise sentence, how to implement a vertical mirror "
    "flip of a 2D Python grid represented as a list of lists."
)


FAILURE_JSON_OUTPUT: Path | None = None
FAILURE_CONTEXT: dict[str, Any] = {}


def fail(message: str) -> NoReturn:
    print(f"\nFAIL: {message}", file=sys.stderr)
    if FAILURE_JSON_OUTPUT is not None:
        try:
            payload = {
                "benchmark_schema_version": 4,
                "benchmark_name": "hf_causal_lm_gpu_benchmark",
                "status": "FAIL",
                "created_utc": datetime.now(timezone.utc).isoformat(),
                "failure_reason": message,
                **FAILURE_CONTEXT,
            }
            FAILURE_JSON_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
            FAILURE_JSON_OUTPUT.write_text(
                json.dumps(payload, indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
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
            "Pre-hardening GPU infrastructure measurement. Output is not "
            "decision-grade evidence until the required hardening gate."
        )
    )
    parser.add_argument("--model-dir", required=True)
    parser.add_argument("--profile-id", required=True)
    parser.add_argument("--run-id", help="Optional experiment/run identifier for provenance.")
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

    if args.max_new_tokens <= 0:
        fail("--max-new-tokens must be positive")
    if args.warmup_runs < 0:
        fail("--warmup-runs must be >= 0")
    if args.measure_runs <= 0:
        fail("--measure-runs must be > 0")
    if not torch.cuda.is_available():
        fail("CUDA is unavailable. Run this benchmark on an NVIDIA CUDA host.")

    model_dir = Path(args.model_dir).expanduser().resolve()
    config, weight_files, physical_bytes, declared_size = validate_model_dir(model_dir)

    quant = config.get("quantization_config")
    quant_method = quant.get("quant_method") if isinstance(quant, dict) else None
    quant_bits = quant.get("bits") if isinstance(quant, dict) else None

    if args.expected_quantization and quant_method != args.expected_quantization:
        fail(
            f"Expected quantization {args.expected_quantization!r}; "
            f"config reports {quant_method!r}"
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

    torch.manual_seed(42)
    torch.cuda.manual_seed_all(42)

    try:
        from transformers import AutoModelForCausalLM, AutoTokenizer
    except Exception as exc:
        fail(f"Could not import Transformers model classes: {exc}")

    tokenizer_start = time.perf_counter()
    try:
        tokenizer = AutoTokenizer.from_pretrained(
            model_dir,
            local_files_only=True,
            trust_remote_code=args.trust_remote_code,
        )
    except Exception as exc:
        fail(f"Tokenizer loading failed: {exc}")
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
        fail(
            "Model loading failed.\n"
            f"Reason: {exc}\n"
            "Capture the exact environment before changing dependencies."
        )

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
            fail("CPU/disk/meta offload is active; strict GPU benchmark rejected the run.")

    try:
        input_device = model.get_input_embeddings().weight.device
    except Exception:
        input_device = next(model.parameters()).device

    parameter_device_types = sorted({str(p.device.type) for p in model.parameters()})
    if args.placement == "single" and any(d != "cuda" for d in parameter_device_types):
        fail(
            "Single-GPU benchmark found non-CUDA model parameters: "
            + ", ".join(parameter_device_types)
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

    def generate_once() -> tuple[torch.Tensor, str, int, float]:
        sync_cuda()
        start = time.perf_counter()

        with torch.inference_mode():
            output_ids = model.generate(
                **model_inputs,
                max_new_tokens=args.max_new_tokens,
                do_sample=False,
                use_cache=True,
                pad_token_id=pad_token_id,
                eos_token_id=tokenizer.eos_token_id,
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
        fail("Measured greedy repetitions produced different token outputs.")

    repository_state = git_state(Path(__file__).resolve().parent)
    benchmark_source_sha256 = sha256_file(Path(__file__).resolve())
    system_prompt_sha256 = hashlib.sha256(SYSTEM_PROMPT.encode("utf-8")).hexdigest()
    test_prompt_sha256 = hashlib.sha256(TEST_PROMPT.encode("utf-8")).hexdigest()

    summary = {
        "benchmark_schema_version": 4,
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
        "seed": 42,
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
        output_path = Path(args.json_output).expanduser().resolve()
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print(f"JSON summary:         {output_path}")

    print("\nRESULT: PASS — offline CUDA model loading and generation completed.")
    print("ARC solving quality:             NOT TESTED.")
    print("End-to-end competition runtime:  NOT TESTED.")
    print("Decision-grade infrastructure evidence: NOT ESTABLISHED (pre-hardening).")
    print("=" * 80)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nInterrupted by user.", file=sys.stderr)
        raise SystemExit(130)
