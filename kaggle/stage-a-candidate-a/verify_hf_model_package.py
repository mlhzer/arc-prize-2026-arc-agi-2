#!/usr/bin/env python3
"""Decision-grade structural/provenance gate for an offline HF/safetensors package.

Verifier scope: portable-load-bearing-v1.

A PASS means only the checks in this file succeeded. It does not establish
Kaggle compatibility, GPU fit, legal eligibility, or ARC quality.

No PyTorch import and no tensor loading. The historical pre-hardening
fingerprint is not computed or relabeled here.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import struct
import sys
import tempfile
from pathlib import Path
from typing import Any


VERIFIER_VERSION = "portable-load-bearing-v1"
MANIFEST_SCHEMA_VERSION = 4
CACHE_PREFIX = ".cache/huggingface/"
LOAD_BEARING_NAMES = {
    "config.json": "config",
    "generation_config.json": "generation_config",
    "tokenizer_config.json": "tokenizer",
    "tokenizer.json": "tokenizer",
    "vocab.json": "tokenizer",
    "merges.txt": "tokenizer",
    "model.safetensors.index.json": "weight_index",
}
ALLOWED_NON_LOADING = {
    ".gitattributes": "vcs",
    "LICENSE": "license",
    "README.md": "documentation",
}
UNSAFE_SUFFIXES = {".py", ".pyc", ".pkl", ".pickle", ".bin", ".pt", ".pth", ".exe", ".dll", ".so"}
DTYPE_BYTES = {
    "BOOL": 1,
    "U8": 1,
    "I8": 1,
    "F8_E4M3": 1,
    "F8_E5M2": 1,
    "F16": 2,
    "BF16": 2,
    "I16": 2,
    "U16": 2,
    "F32": 4,
    "I32": 4,
    "U32": 4,
    "F64": 8,
    "I64": 8,
    "U64": 8,
}


class PackageVerificationError(Exception):
    """A structural package check failed."""


def canonical_json(value: Any) -> bytes:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_json_bytes(data: bytes, *, label: str) -> Any:
    def reject_constant(constant: str) -> None:
        raise PackageVerificationError(f"{label}: non-finite JSON constant {constant}")

    def pairs(items: list[tuple[Any, Any]]) -> dict[str, Any]:
        document: dict[str, Any] = {}
        for key, value in items:
            if not isinstance(key, str):
                raise PackageVerificationError(f"{label}: JSON key is not a string")
            if key in document:
                raise PackageVerificationError(f"{label}: duplicate JSON key {key}")
            document[key] = value
        return document

    try:
        text = data.decode("utf-8")
    except UnicodeError as exc:
        raise PackageVerificationError(f"{label}: not UTF-8") from exc
    try:
        return json.loads(text, object_pairs_hook=pairs, parse_constant=reject_constant)
    except PackageVerificationError:
        raise
    except json.JSONDecodeError as exc:
        raise PackageVerificationError(f"{label}: malformed JSON at line {exc.lineno}: {exc.msg}") from exc


def parse_json_file(path: Path) -> Any:
    return parse_json_bytes(path.read_bytes(), label=path.name)


def atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{path.name}.",
        suffix=".partial",
        dir=path.parent,
    )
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


def _relative(path: Path, root: Path) -> str:
    return path.resolve().relative_to(root.resolve()).as_posix()


def _is_inside(child: Path, parent: Path) -> bool:
    try:
        child.resolve().relative_to(parent.resolve())
    except ValueError:
        return False
    return True


def validate_safetensors_header(path: Path) -> dict[str, dict[str, Any]]:
    size = path.stat().st_size
    if size <= 8:
        raise PackageVerificationError(f"{path.name}: truncated safetensors file")
    with path.open("rb") as handle:
        header_len = struct.unpack("<Q", handle.read(8))[0]
        if header_len <= 0 or header_len > size - 8:
            raise PackageVerificationError(f"{path.name}: invalid header length {header_len}")
        header_raw = handle.read(header_len)
    header = parse_json_bytes(header_raw, label=f"{path.name} header")
    if not isinstance(header, dict) or not header:
        raise PackageVerificationError(f"{path.name}: header is empty")
    data_size = size - 8 - header_len
    intervals: list[tuple[int, int, str]] = []
    tensors: dict[str, dict[str, Any]] = {}
    for name, meta in header.items():
        if name == "__metadata__":
            continue
        if not isinstance(meta, dict):
            raise PackageVerificationError(f"{path.name}: tensor {name} metadata is not an object")
        dtype = meta.get("dtype")
        shape = meta.get("shape")
        offsets = meta.get("data_offsets")
        if dtype not in DTYPE_BYTES:
            raise PackageVerificationError(f"{path.name}: tensor {name} has unsupported dtype {dtype!r}")
        if (
            not isinstance(shape, list)
            or not shape
            or any(type(item) is not int or item < 0 for item in shape)
        ):
            raise PackageVerificationError(f"{path.name}: tensor {name} has an invalid shape")
        if (
            not isinstance(offsets, list)
            or len(offsets) != 2
            or any(type(item) is not int or item < 0 for item in offsets)
        ):
            raise PackageVerificationError(f"{path.name}: tensor {name} has invalid offsets")
        start, end = offsets
        if end < start or end > data_size:
            raise PackageVerificationError(f"{path.name}: tensor {name} offsets exceed the data region")
        expected = 1
        for item in shape:
            expected *= item
        expected *= DTYPE_BYTES[dtype]
        if end - start != expected:
            raise PackageVerificationError(
                f"{path.name}: tensor {name} byte length {end - start} != shape/dtype size {expected}"
            )
        intervals.append((start, end, name))
        tensors[name] = {"dtype": dtype, "shape": shape, "data_offsets": [start, end]}
    if not tensors:
        raise PackageVerificationError(f"{path.name}: no tensors declared")
    intervals.sort()
    for index in range(1, len(intervals)):
        previous_end = intervals[index - 1][1]
        start = intervals[index][0]
        if start < previous_end:
            raise PackageVerificationError(
                f"{path.name}: tensor ranges overlap: {intervals[index - 1][2]} and {intervals[index][2]}"
            )
    return tensors


def _scan_remote_code(value: Any, *, label: str, errors: list[str]) -> None:
    if isinstance(value, dict):
        if value.get("auto_map"):
            errors.append(f"{label}: auto_map declares custom code")
        if value.get("trust_remote_code") is True:
            errors.append(f"{label}: trust_remote_code is true")
        for key, item in value.items():
            if key in {"auto_map", "tokenizer_config"} or "auto_map" in key:
                if item:
                    errors.append(f"{label}: remote-code hook {key}")
            _scan_remote_code(item, label=label, errors=errors)
    elif isinstance(value, list):
        for item in value:
            _scan_remote_code(item, label=label, errors=errors)


def _tokenizer_coherent(model_dir: Path, errors: list[str]) -> dict[str, Any]:
    config_path = model_dir / "tokenizer_config.json"
    if not config_path.is_file():
        errors.append("missing tokenizer_config.json")
        return {}
    try:
        config = parse_json_file(config_path)
    except PackageVerificationError as exc:
        errors.append(str(exc))
        return {}
    if not isinstance(config, dict):
        errors.append("tokenizer_config.json must be an object")
        return {}
    tokenizer_class = config.get("tokenizer_class")
    if not isinstance(tokenizer_class, str) or not tokenizer_class:
        errors.append("tokenizer_config.json has no tokenizer_class")
        tokenizer_class = ""
    if "Fast" in tokenizer_class and not (model_dir / "tokenizer.json").is_file():
        errors.append(f"{tokenizer_class} requires tokenizer.json")
    if tokenizer_class == "Qwen2Tokenizer":
        for name in ("vocab.json", "merges.txt"):
            if not (model_dir / name).is_file():
                errors.append(f"{tokenizer_class} requires {name}")
    model_max_length = config.get("model_max_length")
    if type(model_max_length) is not int or model_max_length <= 0:
        errors.append("tokenizer model_max_length must be a positive integer")
    template = config.get("chat_template")
    template_sha = None
    if template is not None:
        if not isinstance(template, str) or not template.strip():
            errors.append("chat_template must be a non-empty string when present")
        else:
            template_sha = sha256_bytes(template.encode("utf-8"))
    if (model_dir / "tokenizer.json").is_file():
        try:
            tokenizer_json = parse_json_file(model_dir / "tokenizer.json")
        except PackageVerificationError as exc:
            errors.append(str(exc))
            tokenizer_json = None
        if not isinstance(tokenizer_json, dict) or "model" not in tokenizer_json:
            errors.append("tokenizer.json must be an object containing model")
    _scan_remote_code(config, label="tokenizer_config.json", errors=errors)
    return {
        "tokenizer_class": tokenizer_class,
        "model_max_length": model_max_length,
        "chat_template_sha256": template_sha,
    }


def _manifest_differences(expected: Any, actual: list[dict[str, Any]]) -> list[str]:
    if not isinstance(expected, list):
        return ["frozen artifact manifest file list is missing"]
    expected_by_path = {item.get("path"): item for item in expected if isinstance(item, dict)}
    actual_by_path = {item["path"]: item for item in actual}
    differences: list[str] = []
    for path in sorted(set(expected_by_path) - set(actual_by_path)):
        differences.append(f"missing load-bearing file: {path}")
    for path in sorted(set(actual_by_path) - set(expected_by_path)):
        differences.append(f"unexpected load-bearing file: {path}")
    for path in sorted(set(expected_by_path) & set(actual_by_path)):
        left = expected_by_path[path]
        right = actual_by_path[path]
        if left.get("size_bytes") != right.get("size_bytes") or left.get("sha256") != right.get("sha256"):
            differences.append(
                f"hash/size mismatch {path}: "
                f"expected size {left.get('size_bytes')} sha256 {left.get('sha256')}; "
                f"actual size {right.get('size_bytes')} sha256 {right.get('sha256')}"
            )
    if not differences:
        differences.append("portable file identity does not match the frozen artifact manifest")
    return differences


def verify_package(
    model_dir: Path,
    *,
    expect_model_type: str | None,
    expect_architecture: str | None,
    expect_quantization: str | None,
    source_revision: str | None,
    artifact_manifest: dict[str, Any] | None = None,
) -> dict[str, Any]:
    errors: list[str] = []
    if not model_dir.is_dir():
        raise PackageVerificationError(f"model directory not found: {model_dir}")
    for required, label in (
        (expect_model_type, "model type"),
        (expect_architecture, "architecture"),
        (expect_quantization, "quantization"),
        (source_revision, "source revision"),
    ):
        if not required:
            errors.append(f"decision-grade check omitted: {label}")

    inventory: list[dict[str, Any]] = []
    for path in sorted(model_dir.rglob("*")):
        if not path.is_symlink() and path.is_dir():
            continue
        relative = _relative(path, model_dir)
        if path.is_symlink():
            errors.append(f"symlink is not allowed: {relative}")
            continue
        if not path.is_file():
            errors.append(f"non-regular package entry: {relative}")
            continue
        suffix = path.suffix.lower()
        if suffix in UNSAFE_SUFFIXES:
            errors.append(f"unsafe package file: {relative}")
        if relative.startswith(CACHE_PREFIX):
            category = "host_huggingface_cache"
        elif path.parent == model_dir and path.name in LOAD_BEARING_NAMES:
            category = LOAD_BEARING_NAMES[path.name]
        elif path.parent == model_dir and path.suffix == ".safetensors":
            category = "weights"
        elif path.parent == model_dir and path.name in ALLOWED_NON_LOADING:
            category = ALLOWED_NON_LOADING[path.name]
        elif path.parent == model_dir:
            errors.append(f"unexpected root package file: {relative}")
            category = "unexpected"
        else:
            errors.append(f"unexpected nested package file: {relative}")
            category = "unexpected"
        inventory.append(
            {
                "path": relative,
                "size_bytes": path.stat().st_size,
                "sha256": sha256_file(path) if category != "host_huggingface_cache" else None,
                "category": category,
            }
        )

    config_path = model_dir / "config.json"
    config: dict[str, Any] = {}
    if not config_path.is_file():
        errors.append("missing config.json")
    else:
        try:
            parsed = parse_json_file(config_path)
            if not isinstance(parsed, dict):
                errors.append("config.json must be an object")
            else:
                config = parsed
        except PackageVerificationError as exc:
            errors.append(str(exc))
    model_type = config.get("model_type")
    architectures = config.get("architectures") if isinstance(config.get("architectures"), list) else []
    quant = config.get("quantization_config") if isinstance(config.get("quantization_config"), dict) else {}
    quant_method = quant.get("quant_method")
    quant_bits = quant.get("bits")
    if expect_model_type and model_type != expect_model_type:
        errors.append(f"model_type={model_type!r}; expected {expect_model_type!r}")
    if expect_architecture and expect_architecture not in architectures:
        errors.append(f"architecture {expect_architecture!r} not in {architectures!r}")
    if expect_quantization and quant_method != expect_quantization:
        errors.append(f"quant_method={quant_method!r}; expected {expect_quantization!r}")
    _scan_remote_code(config, label="config.json", errors=errors)
    tokenizer_report = _tokenizer_coherent(model_dir, errors)

    revision_verified = False
    if source_revision:
        tree_path = model_dir / ".cache" / "huggingface" / "trees" / f"{source_revision}.json"
        if not tree_path.is_file():
            if artifact_manifest is None:
                errors.append(
                    "source revision is not bound by a Hugging Face cache tree in this package"
                )
        else:
            try:
                tree = parse_json_file(tree_path)
            except PackageVerificationError as exc:
                errors.append(str(exc))
                tree = None
            files = tree.get("files") if isinstance(tree, dict) else None
            if not isinstance(files, dict) or not files:
                errors.append("revision tree does not list package files")
            else:
                revision_verified = True
                for name, meta in files.items():
                    if Path(name).name != name or ".." in Path(name).parts:
                        errors.append(f"revision tree has a non-portable path: {name}")
                        revision_verified = False
                        continue
                    target = model_dir / name
                    expected_size = meta.get("size") if isinstance(meta, dict) else None
                    if not target.is_file() or target.is_symlink():
                        errors.append(f"revision tree file missing: {name}")
                        revision_verified = False
                    elif type(expected_size) is int and target.stat().st_size != expected_size:
                        errors.append(f"revision tree size mismatch: {name}")
                        revision_verified = False

    index_path = model_dir / "model.safetensors.index.json"
    shard_tensors: dict[str, set[str]] = {}
    if not index_path.is_file():
        errors.append("missing model.safetensors.index.json")
        weight_map: dict[str, str] = {}
    else:
        try:
            index = parse_json_file(index_path)
        except PackageVerificationError as exc:
            errors.append(str(exc))
            index = {}
        raw_map = index.get("weight_map") if isinstance(index, dict) else None
        if not isinstance(raw_map, dict) or not raw_map:
            errors.append("weight_map is missing")
            weight_map = {}
        else:
            weight_map = {}
            seen_names: set[str] = set()
            for tensor_name, shard_name in raw_map.items():
                if not isinstance(tensor_name, str) or not isinstance(shard_name, str):
                    errors.append("weight_map entries must be strings")
                    continue
                if tensor_name in weight_map:
                    errors.append(f"duplicate indexed tensor: {tensor_name}")
                shard_path = Path(shard_name)
                if shard_path.is_absolute() or shard_path.name != shard_name or shard_path.suffix != ".safetensors":
                    errors.append(f"unsafe indexed shard path: {shard_name}")
                    continue
                weight_map[tensor_name] = shard_name
                seen_names.add(shard_name)
            for shard_name in sorted(seen_names):
                shard_path = model_dir / shard_name
                if not shard_path.is_file() or shard_path.is_symlink():
                    errors.append(f"indexed shard missing: {shard_name}")
                    continue
                try:
                    tensors = validate_safetensors_header(shard_path)
                except PackageVerificationError as exc:
                    errors.append(str(exc))
                    continue
                shard_tensors[shard_name] = set(tensors)
            indexed_by_shard: dict[str, set[str]] = {}
            for tensor_name, shard_name in weight_map.items():
                indexed_by_shard.setdefault(shard_name, set()).add(tensor_name)
            for shard_name, header_names in shard_tensors.items():
                indexed = indexed_by_shard.get(shard_name, set())
                missing = sorted(indexed - header_names)
                extra = sorted(header_names - indexed)
                if missing:
                    errors.append(f"{shard_name}: indexed tensors missing from header")
                if extra:
                    errors.append(f"{shard_name}: header tensors missing from index")
            present_shards = {
                path.name
                for path in model_dir.glob("*.safetensors")
                if path.is_file() and not path.is_symlink()
            }
            unreferenced = sorted(present_shards - set(shard_tensors))
            if unreferenced:
                errors.append("unreferenced safetensors shards: " + ", ".join(unreferenced))

    load_bearing = []
    for item in inventory:
        if item["category"] in {"config", "generation_config", "tokenizer", "weight_index", "weights"}:
            if item["sha256"] is None:
                errors.append(f"load-bearing file was not hashed: {item['path']}")
            else:
                load_bearing.append(
                    {"path": item["path"], "size_bytes": item["size_bytes"], "sha256": item["sha256"]}
                )
    load_bearing.sort(key=lambda item: item["path"])
    identity_payload = {"files": load_bearing, "scope": VERIFIER_VERSION}
    artifact_sha256 = sha256_bytes(canonical_json(identity_payload))
    revision_source = "cache_tree" if revision_verified else None
    if artifact_manifest is not None:
        expected_files = artifact_manifest.get("portable_load_bearing_files")
        expected_hash = artifact_manifest.get("artifact_manifest_sha256")
        expected_revision = artifact_manifest.get("upstream_revision")
        if expected_files != load_bearing or expected_hash != artifact_sha256:
            errors.extend(_manifest_differences(expected_files, load_bearing))
            errors.append(
                f"artifact manifest sha256 expected {expected_hash} computed {artifact_sha256}"
            )
        elif expected_revision != source_revision:
            errors.append("frozen artifact revision does not match the requested revision")
        else:
            revision_verified = True
            revision_source = "frozen_artifact_manifest" if revision_source is None else revision_source
    max_position = config.get("max_position_embeddings")
    result = {
        "manifest_schema_version": MANIFEST_SCHEMA_VERSION,
        "verifier_version": VERIFIER_VERSION,
        "status": "PASS" if not errors else "FAIL",
        "decision_grade": True,
        "pass_means": "structural_and_provenance_checks_only",
        "not_claimed": [
            "kaggle_compatibility",
            "gpu_fit",
            "legal_eligibility",
            "arc_quality",
        ],
        "model_type": model_type,
        "architectures": architectures,
        "quantization_method": quant_method,
        "quantization_bits": quant_bits,
        "quantization_config": quant or None,
        "torch_dtype": config.get("torch_dtype"),
        "max_position_embeddings": max_position,
        "vocab_size": config.get("vocab_size"),
        "source_revision": source_revision,
        "source_revision_verified_from_cache_tree": revision_source == "cache_tree",
        "source_revision_binding": revision_source,
        "cache_excluded_from_portable_identity": True,
        "tokenizer": tokenizer_report,
        "inventory": inventory,
        "portable_load_bearing_files": load_bearing,
        "artifact_manifest_sha256": artifact_sha256,
        "legacy_pre_hardening_fingerprint": None,
        "errors": errors,
    }
    return result


def _result_bytes(result: dict[str, Any]) -> bytes:
    return (json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Decision-grade offline model package gate.")
    parser.add_argument("--model-dir", required=True)
    parser.add_argument("--expect-model-type")
    parser.add_argument("--expect-architecture")
    parser.add_argument("--expect-quantization")
    parser.add_argument("--source-revision")
    parser.add_argument("--expect-artifact-manifest")
    parser.add_argument("--json-output")
    args = parser.parse_args(argv)
    model_dir = Path(args.model_dir).expanduser().resolve()
    output_path = Path(args.json_output).expanduser().resolve() if args.json_output else None
    if output_path is not None and model_dir.is_dir() and _is_inside(output_path, model_dir):
        print("FAIL: refusing to write JSON inside the model package", file=sys.stderr)
        return 1
    manifest = None
    if args.expect_artifact_manifest:
        manifest_path = Path(args.expect_artifact_manifest).expanduser().resolve()
        if model_dir.is_dir() and _is_inside(manifest_path, model_dir):
            print("FAIL: artifact manifest must not be read from inside the model package", file=sys.stderr)
            return 1
        try:
            manifest = parse_json_file(manifest_path)
        except (OSError, PackageVerificationError) as exc:
            print(f"FAIL: {exc}", file=sys.stderr)
            return 1
    try:
        result = verify_package(
            model_dir,
            expect_model_type=args.expect_model_type,
            expect_architecture=args.expect_architecture,
            expect_quantization=args.expect_quantization,
            source_revision=args.source_revision,
            artifact_manifest=manifest,
        )
    except PackageVerificationError as exc:
        result = {
            "manifest_schema_version": MANIFEST_SCHEMA_VERSION,
            "verifier_version": VERIFIER_VERSION,
            "status": "FAIL",
            "decision_grade": True,
            "pass_means": "structural_and_provenance_checks_only",
            "errors": [str(exc)],
        }
    if result["status"] != "PASS":
        if output_path is not None:
            atomic_write(output_path, _result_bytes(result))
        print("FAIL: " + "; ".join(result.get("errors", [])), file=sys.stderr)
        return 1
    if output_path is not None:
        atomic_write(output_path, _result_bytes(result))
        print(f"JSON manifest: {output_path}")
    print("RESULT: PASS — documented structural/provenance checks passed.")
    print(f"Artifact scope: {VERIFIER_VERSION}")
    print(f"Artifact manifest SHA-256: {result['artifact_manifest_sha256']}")
    print("Kaggle compatibility, GPU fit, legal eligibility, and ARC quality are NOT established.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("Interrupted.", file=sys.stderr)
        raise SystemExit(130)
