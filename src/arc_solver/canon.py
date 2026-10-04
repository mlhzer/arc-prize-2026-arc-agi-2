"""Domain-separated canonical JSON identities."""

from __future__ import annotations

import hashlib
import json
from typing import Any


SCHEMA_VERSION = 1

DOMAIN_GRID = "arc.grid"
DOMAIN_PROPOSAL = "arc.proposal"
DOMAIN_PREDICTION = "arc.prediction"
DOMAIN_EVALUATION = "arc.evaluation"
DOMAIN_TASK_LIST = "arc.task_list"
DOMAIN_CONFIG = "arc.config"


def canonical_json_bytes(value: Any) -> bytes:
    """Return UTF-8 canonical JSON.

    Key order is normalized. NaN and Infinity are rejected. The encoding does
    not depend on host paths, clocks, or dictionary insertion order.
    """

    try:
        text = json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        )
    except (TypeError, ValueError) as exc:
        raise ValueError(f"value is not canonical JSON: {exc}") from exc
    return text.encode("utf-8")


def content_sha256(domain: str, schema_version: int, payload: Any) -> str:
    """Hash ``domain:schema_version:`` plus canonical JSON bytes."""

    if not domain or ":" in domain:
        raise ValueError("domain must be a non-empty string without colons")
    if type(schema_version) is not int or schema_version < 1:
        raise ValueError("schema_version must be a positive integer")
    prefix = f"{domain}:{schema_version}:".encode("utf-8")
    return hashlib.sha256(prefix + canonical_json_bytes(payload)).hexdigest()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()
