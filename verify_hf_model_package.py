#!/usr/bin/env python3
"""
Pre-hardening CPU-only structural/provenance verifier for an offline
Hugging Face/safetensors model package.

No PyTorch import. No model tensor loading. The utility checks package
structure, explicit expectations, safetensors container headers, selected
provenance metadata, and a scoped reproducibility fingerprint.

A PASS means only that the package satisfied the checks actually performed
here. It is not a complete whole-package/full-content fingerprint, package
acceptance, Kaggle compatibility, legal eligibility, or ARC-quality result.

This utility is not decision-grade until its later hardening gate completes.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import struct
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, NoReturn


TOKENIZER_ARTIFACTS = (
    "tokenizer.json",
    "tokenizer.model",
    "spiece.model",
    "vocab.json",
)

SMALL_PROVENANCE_FILES = (
    "config.json",
    "generation_config.json",
    "tokenizer_config.json",
    "tokenizer.json",
    "special_tokens_map.json",
    "added_tokens.json",
    "vocab.json",
    "merges.txt",
    "model.safetensors.index.json",
    "README.md",
    "LICENSE",
    "LICENSE.txt",
    "LICENSE.md",
    "COPYING",
)


def fail(message: str) -> NoReturn:
    print(f"FAIL: {message}", file=sys.stderr)
    raise SystemExit(1)


def warn(message: str) -> None:
    print(f"WARNING: {message}", file=sys.stderr)


def gib(value: int) -> str:
    return f"{value / (1024 ** 3):.2f} GiB"


def read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        fail(f"Could not read JSON {path.name}: {exc}")
    if not isinstance(value, dict):
        fail(f"Expected a JSON object in {path.name}")
    return value


def sha256_file(path: Path, chunk_size: int = 8 * 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(chunk_size):
            digest.update(chunk)
    return digest.hexdigest()


def canonical_sha256(value: Any) -> str:
    payload = json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def safe_relative_shard_name(name: str) -> str:
    p = Path(name)
    if p.is_absolute() or p.name != name or any(part == ".." for part in p.parts):
        fail(f"Unsafe/non-flat safetensors shard path in index: {name!r}")
    if p.suffix != ".safetensors":
        fail(f"Indexed weight is not a .safetensors file: {name!r}")
    return name


def validate_safetensors_container(path: Path) -> dict[str, Any]:
    size = path.stat().st_size
    if size <= 8:
        fail(f"Safetensors shard is empty/truncated: {path.name}")

    with path.open("rb") as handle:
        raw = handle.read(8)
        header_len = struct.unpack("<Q", raw)[0]
        if header_len <= 0 or header_len > size - 8:
            fail(f"Invalid safetensors header length in {path.name}: {header_len}")
        header_raw = handle.read(header_len)

    try:
        header = json.loads(header_raw.decode("utf-8"))
    except Exception as exc:
        fail(f"Invalid safetensors JSON header in {path.name}: {exc}")

    if not isinstance(header, dict) or not header:
        fail(f"Safetensors header has no tensor metadata: {path.name}")

    tensor_entries = [k for k in header if k != "__metadata__"]
    if not tensor_entries:
        fail(f"Safetensors shard declares no tensors: {path.name}")

    return {
        "file": path.name,
        "size_bytes": size,
        "header_bytes": int(header_len),
        "tensor_entries": len(tensor_entries),
    }


def resolve_weight_files(model_dir: Path) -> tuple[list[Path], int | None, list[str]]:
    index_path = model_dir / "model.safetensors.index.json"
    unreferenced: list[str] = []

    if index_path.is_file():
        index = read_json(index_path)
        weight_map = index.get("weight_map")
        if not isinstance(weight_map, dict) or not weight_map:
            fail("model.safetensors.index.json has no usable weight_map")

        names = sorted({safe_relative_shard_name(str(name)) for name in weight_map.values()})
        files = [model_dir / name for name in names]
        missing = [p.name for p in files if not p.is_file()]
        if missing:
            fail("Missing referenced shard(s): " + ", ".join(missing))

        present = {p.name for p in model_dir.glob("*.safetensors")}
        unreferenced = sorted(present - set(names))

        metadata = index.get("metadata")
        declared_size = (
            metadata.get("total_size")
            if isinstance(metadata, dict) and isinstance(metadata.get("total_size"), int)
            else None
        )
        if declared_size is not None and declared_size <= 0:
            fail("Index metadata.total_size must be positive when present")

        return files, declared_size, unreferenced

    safetensors = sorted(model_dir.glob("*.safetensors"))
    if safetensors:
        return safetensors, None, []

    fail("No safetensors weights or model.safetensors.index.json found")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model-dir", required=True)
    parser.add_argument("--expect-model-type")
    parser.add_argument("--expect-architecture")
    parser.add_argument("--expect-quantization")
    parser.add_argument("--source-revision")
    parser.add_argument(
        "--allow-remote-code-metadata",
        action="store_true",
        help="Allow non-empty config.auto_map metadata after explicit review.",
    )
    parser.add_argument(
        "--hash-weights",
        action="store_true",
        help=(
            "Also SHA256 indexed weight-shard contents. The resulting identity "
            "covers selected package metadata/artifacts plus those indexed "
            "weight contents, not a complete whole-package fingerprint."
        ),
    )
    parser.add_argument("--json-output")
    args = parser.parse_args()

    model_dir_input = args.model_dir
    model_dir = Path(model_dir_input).expanduser().resolve()
    if not model_dir.is_dir():
        fail(f"Model directory not found: {model_dir}")

    config_path = model_dir / "config.json"
    if not config_path.is_file():
        fail("Missing config.json")
    config = read_json(config_path)

    errors: list[str] = []
    warnings: list[str] = []

    model_type = config.get("model_type")
    architectures = config.get("architectures")
    architectures = architectures if isinstance(architectures, list) else []

    quant = config.get("quantization_config")
    quant_method = quant.get("quant_method") if isinstance(quant, dict) else None
    quant_bits = quant.get("bits") if isinstance(quant, dict) else None

    if args.expect_model_type and model_type != args.expect_model_type:
        errors.append(f"model_type={model_type!r}; expected {args.expect_model_type!r}")
    if args.expect_architecture and args.expect_architecture not in architectures:
        errors.append(
            f"architecture {args.expect_architecture!r} not found in {architectures!r}"
        )
    if args.expect_quantization and quant_method != args.expect_quantization:
        errors.append(
            f"quant_method={quant_method!r}; expected {args.expect_quantization!r}"
        )

    auto_map = config.get("auto_map")
    if auto_map and not args.allow_remote_code_metadata:
        errors.append(
            "config.auto_map is present; package may require custom/remote code. "
            "Review explicitly or pass --allow-remote-code-metadata."
        )

    tokenizer_files = [
        name for name in TOKENIZER_ARTIFACTS if (model_dir / name).is_file()
    ]
    if not tokenizer_files:
        errors.append(
            "No recognized tokenizer vocabulary/model artifact was found "
            "(tokenizer_config.json alone is insufficient)."
        )

    weight_files, declared_size, unreferenced = resolve_weight_files(model_dir)
    if unreferenced:
        errors.append(
            "Unreferenced .safetensors shard(s) present alongside indexed weights: "
            + ", ".join(unreferenced)
        )

    shard_checks = [validate_safetensors_container(path) for path in weight_files]
    physical_bytes = sum(item["size_bytes"] for item in shard_checks)
    if declared_size is not None and declared_size > physical_bytes:
        errors.append(
            f"Declared tensor bytes ({declared_size}) exceed physical shard bytes "
            f"({physical_bytes})."
        )

    provenance_files = {
        name: {
            "size_bytes": (model_dir / name).stat().st_size,
            "sha256": sha256_file(model_dir / name),
        }
        for name in SMALL_PROVENANCE_FILES
        if (model_dir / name).is_file()
    }

    weight_entries: list[dict[str, Any]] = []
    if args.hash_weights:
        print("Hashing model weights; this may take time...")
    for path in weight_files:
        entry: dict[str, Any] = {
            "file": path.name,
            "size_bytes": path.stat().st_size,
        }
        if args.hash_weights:
            entry["sha256"] = sha256_file(path)
        weight_entries.append(entry)

    license_file = next(
        (
            name
            for name in ("LICENSE", "LICENSE.txt", "LICENSE.md", "COPYING")
            if (model_dir / name).is_file()
        ),
        None,
    )
    if not license_file:
        warnings.append("No local license file was found; legal eligibility is not established.")

    package_identity_payload = {
        "model_type": model_type,
        "architectures": architectures,
        "quantization_method": quant_method,
        "quantization_bits": quant_bits,
        "source_revision": args.source_revision,
        "provenance_files": provenance_files,
        "weight_files": weight_entries,
    }
    fingerprint_scope = (
        "selected-metadata-artifacts+indexed-weight-contents"
        if args.hash_weights
        else "selected-metadata-artifacts+weight-sizes"
    )
    package_fingerprint = canonical_sha256(package_identity_payload)

    manifest = {
        "manifest_schema_version": 3,
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "status": "PASS" if not errors else "FAIL",
        "verifier_source_sha256": sha256_file(Path(__file__).resolve()),
        "argv": sys.argv[1:],
        "model_dir_input": model_dir_input,
        "model_dir_name": model_dir.name,
        "source_revision": args.source_revision,
        "expectations": {
            "model_type": args.expect_model_type,
            "architecture": args.expect_architecture,
            "quantization": args.expect_quantization,
        },
        "model_type": model_type,
        "architectures": architectures,
        "quantization_method": quant_method,
        "quantization_bits": quant_bits,
        "auto_map_present": bool(auto_map),
        "tokenizer_artifacts": tokenizer_files,
        "physical_weight_bytes": physical_bytes,
        "declared_tensor_bytes": declared_size,
        "weight_files": weight_entries,
        "safetensors_container_checks": shard_checks,
        "provenance_files": provenance_files,
        "package_fingerprint_scope": fingerprint_scope,
        "package_fingerprint_sha256": package_fingerprint,
        "local_license_file": license_file,
        "errors": errors,
        "warnings": warnings,
    }

    if args.json_output:
        output_path = Path(args.json_output).expanduser().resolve()
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(
            json.dumps(manifest, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        print(f"JSON manifest:        {output_path}")

    print("MODEL PACKAGE VERIFICATION")
    print(f"Model directory:      {model_dir}")
    print(f"Model type:           {model_type or 'unknown'}")
    print(f"Architectures:        {architectures or ['unknown']}")
    print(
        f"Quantization:         {quant_method or 'not declared'} "
        f"({quant_bits if quant_bits is not None else 'unknown'}-bit)"
    )
    print(f"Tokenizer artifacts:  {', '.join(tokenizer_files) if tokenizer_files else 'NONE'}")
    print(f"Weight files:         {len(weight_files)}")
    print(f"Physical weight size: {gib(physical_bytes)}")
    if declared_size is not None:
        print(f"Declared tensor size: {gib(declared_size)}")
    print(f"Fingerprint scope:    {fingerprint_scope}")
    print(f"Package fingerprint:  {package_fingerprint}")
    print(f"Local license file:   {license_file or 'not found'}")

    for message in warnings:
        warn(message)
    if errors:
        for message in errors:
            print(f"ERROR: {message}", file=sys.stderr)
        print("RESULT: FAIL — package did not satisfy strict verification.", file=sys.stderr)
        raise SystemExit(1)

    print("RESULT: PASS — structural/provenance checks actually performed were satisfied.")
    print("Fingerprint scope is selected metadata/artifacts, not a complete package hash.")
    print("Package acceptance, Kaggle compatibility, legal eligibility, and ARC quality are NOT established.")
    print("This utility is pre-hardening and not decision-grade.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nInterrupted by user.", file=sys.stderr)
        raise SystemExit(130)
