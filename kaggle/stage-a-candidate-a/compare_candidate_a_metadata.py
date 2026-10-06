#!/usr/bin/env python3
"""Compare frozen Candidate A metadata with an observed Kaggle snapshot.

This diagnostic does not change the frozen artifact, profile, or verifier.
A directory or observation snapshot must contain the exact file bytes.
Reported hashes alone are not enough for a semantic diff.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import tempfile
from pathlib import Path
from typing import Any


DIAGNOSTIC_NAME = "candidate-a-metadata-compare"
SCHEMA_VERSION = 1
METADATA_FILES = ("config.json", "generation_config.json", "tokenizer_config.json")
CANDIDATE_ID = "qwen2.5-coder-14b-instruct-awq-eb3172f06a6d6b3a15f08947b0668d782e4d2d2c"
FROZEN_MANIFEST_SHA256 = "a0d6f8ee6eb0daf3666ff0174afe000651dc1597b0307394bfb12e8f13dcac73"

CONFIG_CLASSES = {
    "architectures": "ARCHITECTURE",
    "attention_dropout": "ARCHITECTURE",
    "bos_token_id": "TOKENIZATION",
    "eos_token_id": "TOKENIZATION",
    "hidden_act": "ARCHITECTURE",
    "hidden_size": "ARCHITECTURE",
    "initializer_range": "ARCHITECTURE",
    "intermediate_size": "ARCHITECTURE",
    "max_position_embeddings": "ARCHITECTURE",
    "max_window_layers": "ARCHITECTURE",
    "model_type": "MODEL_IDENTITY",
    "num_attention_heads": "ARCHITECTURE",
    "num_hidden_layers": "ARCHITECTURE",
    "num_key_value_heads": "ARCHITECTURE",
    "quantization_config": "QUANTIZATION",
    "rms_norm_eps": "ARCHITECTURE",
    "rope_scaling": "ARCHITECTURE",
    "rope_theta": "ARCHITECTURE",
    "sliding_window": "ARCHITECTURE",
    "tie_word_embeddings": "ARCHITECTURE",
    "torch_dtype": "RUNTIME_COMPATIBILITY",
    "transformers_version": "VERSION_METADATA",
    "use_cache": "GENERATION_BEHAVIOR",
    "use_sliding_window": "ARCHITECTURE",
    "vocab_size": "TOKENIZATION",
}
TOKENIZER_CLASSES = {
    "add_bos_token": "TOKENIZATION",
    "add_prefix_space": "TOKENIZATION",
    "added_tokens_decoder": "TOKENIZATION",
    "additional_special_tokens": "TOKENIZATION",
    "bos_token": "TOKENIZATION",
    "chat_template": "TOKENIZATION",
    "clean_up_tokenization_spaces": "TOKENIZATION",
    "eos_token": "TOKENIZATION",
    "errors": "TOKENIZATION",
    "model_max_length": "TOKENIZATION",
    "pad_token": "TOKENIZATION",
    "split_special_tokens": "TOKENIZATION",
    "tokenizer_class": "TOKENIZATION",
    "unk_token": "TOKENIZATION",
}
GENERATION_CLASSES = {
    "bos_token_id": "GENERATION_BEHAVIOR",
    "do_sample": "GENERATION_BEHAVIOR",
    "eos_token_id": "GENERATION_BEHAVIOR",
    "pad_token_id": "GENERATION_BEHAVIOR",
    "repetition_penalty": "GENERATION_BEHAVIOR",
    "temperature": "GENERATION_BEHAVIOR",
    "top_k": "GENERATION_BEHAVIOR",
    "top_p": "GENERATION_BEHAVIOR",
    "transformers_version": "VERSION_METADATA",
}
MATERIAL_CLASSES = {
    "MODEL_IDENTITY",
    "ARCHITECTURE",
    "QUANTIZATION",
    "TOKENIZATION",
    "RUNTIME_COMPATIBILITY",
    "UNKNOWN_REQUIRES_REVIEW",
}
SAMPLING_FIELDS_DISABLED_BY_GREEDY = {"temperature", "top_k", "top_p"}
OVERRIDDEN_SENTENCE = (
    "Potentially behavior-relevant at generic Transformers defaults, "
    "but overridden by frozen Stage-A profile."
)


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


def parse_json_bytes(data: bytes) -> tuple[Any | None, str | None]:
    try:
        text = data.decode("utf-8")
    except UnicodeError as exc:
        return None, f"not UTF-8: {exc}"
    try:
        return json.loads(text), None
    except json.JSONDecodeError as exc:
        return None, f"malformed JSON at line {exc.lineno}: {exc.msg}"


def _top_key(path: str) -> str:
    return path.split(".", 1)[0].split("[", 1)[0]


def classify_field(filename: str, path: str) -> str:
    key = _top_key(path)
    if filename == "config.json":
        if key == "quantization_config":
            return "QUANTIZATION"
        return CONFIG_CLASSES.get(key, "UNKNOWN_REQUIRES_REVIEW")
    if filename == "generation_config.json":
        return GENERATION_CLASSES.get(key, "UNKNOWN_REQUIRES_REVIEW")
    if filename == "tokenizer_config.json":
        return TOKENIZER_CLASSES.get(key, "UNKNOWN_REQUIRES_REVIEW")
    return "UNKNOWN_REQUIRES_REVIEW"


def _stage_a_controls(profile: dict[str, Any]) -> dict[str, Any]:
    generation = profile.get("generation") if isinstance(profile.get("generation"), dict) else {}
    return {
        "do_sample": generation.get("do_sample"),
        "num_beams": generation.get("num_beams"),
        "use_cache": generation.get("use_cache"),
        "max_new_tokens": profile.get("max_new_tokens"),
        "eos_policy": profile.get("eos_policy"),
        "context_limit": profile.get("context_limit"),
        "explicit_generate_keys": [
            "do_sample",
            "eos_token_id",
            "max_new_tokens",
            "num_beams",
            "pad_token_id",
            "use_cache",
        ],
    }


def stage_a_relevance(filename: str, path: str, profile: dict[str, Any]) -> str:
    key = _top_key(path)
    controls = _stage_a_controls(profile)
    if filename == "generation_config.json" and key in SAMPLING_FIELDS_DISABLED_BY_GREEDY:
        if controls["do_sample"] is False:
            return OVERRIDDEN_SENTENCE
        return "Not overridden. Sampling parameters can affect generation."
    if filename == "generation_config.json" and key == "do_sample":
        if controls["do_sample"] is False:
            return OVERRIDDEN_SENTENCE
        return "Not overridden."
    if filename == "generation_config.json" and key == "repetition_penalty":
        return (
            "Not passed by the frozen Stage-A generate() call. "
            "Transformers may still apply generation_config.repetition_penalty "
            "during greedy decoding."
        )
    if filename == "generation_config.json" and key == "eos_token_id":
        return (
            "Not overridden. The frozen profile preserves generation_config.eos_token_id "
            "instead of pinning one tokenizer EOS id."
        )
    if filename == "generation_config.json" and key == "pad_token_id":
        return (
            "Stage A passes tokenizer.pad_token_id, not generation_config.pad_token_id, "
            "unless the tokenizer pad id is absent."
        )
    if filename == "generation_config.json" and key == "transformers_version":
        return "Not read by the frozen Stage-A benchmark."
    if filename == "tokenizer_config.json" and key == "chat_template":
        return "Not ignored. Stage A calls apply_chat_template, so a template change can change prompt tokens."
    if filename == "tokenizer_config.json" and key == "model_max_length":
        return (
            f"Profile context_limit is {controls['context_limit']}, but the benchmark "
            "does not assign tokenizer.model_max_length from the profile."
        )
    if filename == "config.json" and key == "transformers_version":
        return "Version stamp in config.json. Not used as a Stage-A acceptance check."
    if filename == "config.json" and key in {"model_type", "architectures", "quantization_config", "torch_dtype", "vocab_size"}:
        return "Load-bearing for model construction. Not overridden by the Stage-A profile."
    return "Not explicitly overridden by the frozen Stage-A generate() arguments."


def _values_equal(left: Any, right: Any) -> bool:
    return left == right


def field_diffs(filename: str, left: Any, right: Any, profile: dict[str, Any], prefix: str = "") -> list[dict[str, Any]]:
    diffs: list[dict[str, Any]] = []
    if isinstance(left, dict) and isinstance(right, dict):
        for key in sorted(set(left) | set(right)):
            path = f"{prefix}.{key}" if prefix else key
            if key not in left:
                diffs.append(_diff(filename, path, "added", None, right[key], profile))
            elif key not in right:
                diffs.append(_diff(filename, path, "removed", left[key], None, profile))
            else:
                diffs.extend(field_diffs(filename, left[key], right[key], profile, path))
        return diffs
    if isinstance(left, list) and isinstance(right, list):
        if left == right:
            return []
        width = max(len(left), len(right))
        for index in range(width):
            path = f"{prefix}[{index}]"
            if index >= len(left):
                diffs.append(_diff(filename, path, "added", None, right[index], profile))
            elif index >= len(right):
                diffs.append(_diff(filename, path, "removed", left[index], None, profile))
            elif not _values_equal(left[index], right[index]):
                if isinstance(left[index], (dict, list)) and isinstance(right[index], (dict, list)):
                    diffs.extend(field_diffs(filename, left[index], right[index], profile, path))
                else:
                    diffs.append(_diff(filename, path, "changed", left[index], right[index], profile))
        return diffs
    if not _values_equal(left, right):
        diffs.append(_diff(filename, prefix or "$", "changed", left, right, profile))
    return diffs


def _diff(filename: str, path: str, change: str, offline: Any, kaggle: Any, profile: dict[str, Any]) -> dict[str, Any]:
    classification = classify_field(filename, path)
    return {
        "change": change,
        "classification": classification,
        "kaggle": kaggle,
        "offline": offline,
        "path": path,
        "stage_a_relevance": stage_a_relevance(filename, path, profile),
    }


def _file_record(name: str, offline: bytes | None, kaggle: bytes | None, profile: dict[str, Any]) -> dict[str, Any]:
    record: dict[str, Any] = {
        "byte_equal": offline is not None and offline == kaggle,
        "canonical_json_equal": False,
        "diffs": [],
        "kaggle_parse_error": None,
        "kaggle_sha256": sha256_bytes(kaggle) if kaggle is not None else None,
        "kaggle_size_bytes": len(kaggle) if kaggle is not None else None,
        "name": name,
        "offline_parse_error": None,
        "offline_sha256": sha256_bytes(offline) if offline is not None else None,
        "offline_size_bytes": len(offline) if offline is not None else None,
        "present_in_kaggle": kaggle is not None,
        "present_offline": offline is not None,
        "sha256_equal": False,
        "size_equal": False,
    }
    record["sha256_equal"] = (
        record["offline_sha256"] is not None and record["offline_sha256"] == record["kaggle_sha256"]
    )
    record["size_equal"] = (
        record["offline_size_bytes"] is not None
        and record["offline_size_bytes"] == record["kaggle_size_bytes"]
    )
    if offline is None or kaggle is None:
        return record
    offline_json, offline_error = parse_json_bytes(offline)
    kaggle_json, kaggle_error = parse_json_bytes(kaggle)
    record["offline_parse_error"] = offline_error
    record["kaggle_parse_error"] = kaggle_error
    if offline_error or kaggle_error or not isinstance(offline_json, (dict, list)) or not isinstance(kaggle_json, (dict, list)):
        return record
    record["canonical_json_equal"] = canonical_json(offline_json) == canonical_json(kaggle_json)
    if not record["canonical_json_equal"]:
        record["diffs"] = field_diffs(name, offline_json, kaggle_json, profile)
    return record


def disposition(records: list[dict[str, Any]]) -> tuple[str, str]:
    if any(not item["present_offline"] or not item["present_in_kaggle"] for item in records):
        return "INSUFFICIENT_EVIDENCE", "One or more required metadata files are missing."
    if any(item["offline_parse_error"] or item["kaggle_parse_error"] for item in records):
        return "INSUFFICIENT_EVIDENCE", "One or more metadata files did not parse as JSON."
    if all(item["byte_equal"] for item in records):
        return "BYTE_IDENTICAL", "All three metadata files have identical bytes."
    diffs = [diff for item in records for diff in item["diffs"]]
    if not diffs and all(item["canonical_json_equal"] for item in records):
        return (
            "SEMANTICALLY_EQUIVALENT_FOR_STAGE_A_PENDING_RUNTIME_CONFIRMATION",
            "Canonical JSON matches. Byte differences do not change parsed fields.",
        )
    material = False
    for diff in diffs:
        classification = diff["classification"]
        if diff["stage_a_relevance"] == OVERRIDDEN_SENTENCE:
            continue
        if classification in MATERIAL_CLASSES or classification == "GENERATION_BEHAVIOR":
            material = True
    if material:
        return (
            "MATERIAL_DIFFERENCE_REQUIRES_REVIEW",
            "At least one difference can affect loading, tokenization, or generation and is not fully overridden.",
        )
    return (
        "SEMANTICALLY_EQUIVALENT_FOR_STAGE_A_PENDING_RUNTIME_CONFIRMATION",
        "Parsed differences are version metadata or sampling fields disabled by the frozen greedy profile.",
    )


def load_profile(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("profile must be a JSON object")
    return value


def read_directory_files(directory: Path) -> dict[str, bytes | None]:
    files: dict[str, bytes | None] = {}
    for name in METADATA_FILES:
        path = directory / name
        files[name] = path.read_bytes() if path.is_file() else None
    return files


def read_observation(path: Path) -> tuple[dict[str, bytes | None], dict[str, Any]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or payload.get("kind") != "observed_runtime_snapshot":
        raise ValueError("observation is not an observed_runtime_snapshot")
    files: dict[str, bytes | None] = {}
    for name in METADATA_FILES:
        item = payload.get("files", {}).get(name)
        if not isinstance(item, dict) or "content_utf8" not in item:
            files[name] = None
            continue
        content = item["content_utf8"]
        if not isinstance(content, str):
            raise ValueError(f"{name} observation content must be a string")
        data = content.encode("utf-8")
        recorded = item.get("sha256")
        if isinstance(recorded, str) and recorded.lower() != sha256_bytes(data):
            raise ValueError(f"{name} observation sha256 does not match its content")
        files[name] = data
    return files, payload


def emit_observation(model_dir: Path, resource_id: str, output: Path, observed_at: str | None) -> dict[str, Any]:
    files: dict[str, Any] = {}
    for name in METADATA_FILES:
        path = model_dir / name
        if not path.is_file():
            raise FileNotFoundError(f"missing {name}")
        data = path.read_bytes()
        text = data.decode("utf-8")
        files[name] = {
            "content_utf8": text,
            "sha256": sha256_bytes(data),
            "size_bytes": len(data),
            "source_path": str(path),
        }
    payload: dict[str, Any] = {
        "files": files,
        "kind": "observed_runtime_snapshot",
        "not_an_independently_verified_upstream_source": True,
        "resource_id": resource_id,
        "schema_version": SCHEMA_VERSION,
    }
    if observed_at is not None:
        payload["observed_at"] = observed_at
    atomic_write(output, (json.dumps(payload, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))
    return payload


def compare(offline_files: dict[str, bytes | None], kaggle_files: dict[str, bytes | None], profile: dict[str, Any]) -> dict[str, Any]:
    records = [_file_record(name, offline_files.get(name), kaggle_files.get(name), profile) for name in METADATA_FILES]
    label, reason = disposition(records)
    return {
        "candidate_id": CANDIDATE_ID,
        "diagnostic": DIAGNOSTIC_NAME,
        "disposition": label,
        "disposition_reason": reason,
        "files": records,
        "frozen_artifact_manifest_sha256": FROZEN_MANIFEST_SHA256,
        "schema_version": SCHEMA_VERSION,
        "stage_a_controls": _stage_a_controls(profile),
    }


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Candidate A metadata comparison",
        "",
        f"Disposition: `{report['disposition']}`",
        "",
        report["disposition_reason"],
        "",
        f"Candidate: `{report['candidate_id']}`",
        "",
        f"Frozen manifest: `{report['frozen_artifact_manifest_sha256']}`",
        "",
        "This report does not change the frozen artifact identity.",
        "",
    ]
    for item in report["files"]:
        lines.extend(
            [
                f"## {item['name']}",
                "",
                f"- byte equal: {item['byte_equal']}",
                f"- sha256 equal: {item['sha256_equal']}",
                f"- size equal: {item['size_equal']}",
                f"- canonical JSON equal: {item['canonical_json_equal']}",
                f"- offline sha256: `{item['offline_sha256']}`",
                f"- kaggle sha256: `{item['kaggle_sha256']}`",
                f"- offline bytes: {item['offline_size_bytes']}",
                f"- kaggle bytes: {item['kaggle_size_bytes']}",
                "",
            ]
        )
        if item["offline_parse_error"] or item["kaggle_parse_error"]:
            lines.append(f"Parse error: offline={item['offline_parse_error']}; kaggle={item['kaggle_parse_error']}")
            lines.append("")
        if not item["diffs"]:
            lines.append("No parsed field differences.")
            lines.append("")
            continue
        for diff in item["diffs"]:
            lines.extend(
                [
                    f"- `{diff['path']}` {diff['change']} [{diff['classification']}]",
                    f"  - offline: `{diff['offline']}`",
                    f"  - kaggle: `{diff['kaggle']}`",
                    f"  - Stage A: {diff['stage_a_relevance']}",
                ]
            )
        lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Compare Candidate A metadata with a Kaggle observation.")
    parser.add_argument("--offline-model-dir", type=Path)
    parser.add_argument("--kaggle-model-dir", type=Path)
    parser.add_argument("--observation", type=Path)
    parser.add_argument("--profile", type=Path, required=True)
    parser.add_argument("--json-output", type=Path)
    parser.add_argument("--markdown-output", type=Path)
    parser.add_argument("--emit-observation", action="store_true")
    parser.add_argument("--model-dir", type=Path)
    parser.add_argument("--resource-id")
    parser.add_argument("--observed-at")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    if args.emit_observation:
        if args.model_dir is None or args.resource_id is None or args.output is None:
            parser.error("--emit-observation requires --model-dir, --resource-id, and --output")
        emit_observation(args.model_dir, args.resource_id, args.output, args.observed_at)
        print(f"observation={args.output}")
        return 0
    if args.offline_model_dir is None:
        parser.error("--offline-model-dir is required unless --emit-observation is set")
    profile = load_profile(args.profile)
    offline_files = read_directory_files(args.offline_model_dir)
    source: dict[str, Any]
    if args.observation is not None:
        kaggle_files, observation = read_observation(args.observation)
        source = {"kind": "observation", "path": str(args.observation), "resource_id": observation.get("resource_id")}
    elif args.kaggle_model_dir is not None:
        kaggle_files = read_directory_files(args.kaggle_model_dir)
        source = {"kind": "directory", "path": str(args.kaggle_model_dir)}
    else:
        kaggle_files = {name: None for name in METADATA_FILES}
        source = {"kind": "absent", "reason": "No Kaggle directory or exact observation snapshot was provided."}
    report = compare(offline_files, kaggle_files, profile)
    report["kaggle_source"] = source
    report["offline_model_dir"] = str(args.offline_model_dir)
    encoded = (json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")
    if args.json_output is not None:
        atomic_write(args.json_output, encoded)
    if args.markdown_output is not None:
        atomic_write(args.markdown_output, render_markdown(report).encode("utf-8"))
    print(report["disposition"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
