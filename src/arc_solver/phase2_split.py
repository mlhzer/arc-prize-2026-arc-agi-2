"""Deterministic Phase-2 training split.

Allocation uses only task IDs and the exposure ledger. It does not read
solutions, solver scores, or grids.

Clean training IDs are ordered by ``sha256("arc.phase2.split.v1:1:" +
canonical JSON of the task ID)``. Largest-remainder rounding with weights
70/15/15 assigns counts. Remainder units go to the largest fractional part,
with ties broken toward development, then decision, then sealed confirmation.

Known exposed IDs never enter decision or sealed confirmation. Exposed
training IDs are appended to development in lexicographic order and stay
flagged.
"""

from __future__ import annotations

from dataclasses import dataclass

from arc_solver.canon import SCHEMA_VERSION, content_sha256
from arc_solver.split import EXPLICIT_TARGET_TASK_IDS, SPECIAL_HANDLING_TASK_IDS
from arc_solver.types import ArcValidationError


SPLIT_RULE_ID = "phase2-hash-split-v1"
SPLIT_DOMAIN = "arc.phase2.split.v1"
DEVELOPMENT_SPLIT_ID = "phase2-development-v1"
DECISION_SPLIT_ID = "phase2-decision-v1"
SEALED_SPLIT_ID = "phase2-sealed-confirmation-v1"

# official_example rows in docs/exposure-ledger.md, schema version 1.
OFFICIAL_EXAMPLE_TASK_IDS = frozenset(
    {
        "898e7135",
        "b5ca7ac4",
        "cbebaa4b",
        "e3721c99",
    }
)

FORBIDDEN_DECISION_OR_SEALED_IDS = frozenset(EXPLICIT_TARGET_TASK_IDS) | SPECIAL_HANDLING_TASK_IDS | OFFICIAL_EXAMPLE_TASK_IDS

_WEIGHTS = (
    ("development", 70),
    ("decision", 15),
    ("sealed", 15),
)
_PRIORITY = {"development": 0, "decision": 1, "sealed": 2}


@dataclass(frozen=True, slots=True)
class Phase2Allocation:
    development_ids: tuple[str, ...]
    decision_ids: tuple[str, ...]
    sealed_ids: tuple[str, ...]
    exposed_development_ids: tuple[str, ...]
    clean_count: int
    development_count: int
    decision_count: int
    sealed_count: int


def split_sort_key(task_id: str) -> tuple[str, str]:
    return content_sha256(SPLIT_DOMAIN, SCHEMA_VERSION, task_id), task_id


def allocation_counts(clean_count: int) -> tuple[int, int, int]:
    if clean_count < 0:
        raise ArcValidationError("clean task count cannot be negative")
    floors = {name: clean_count * weight // 100 for name, weight in _WEIGHTS}
    remainder = clean_count - sum(floors.values())
    order = sorted(
        _WEIGHTS,
        key=lambda item: (-(clean_count * item[1] % 100), _PRIORITY[item[0]]),
    )
    for index in range(remainder):
        floors[order[index][0]] += 1
    return floors["development"], floors["decision"], floors["sealed"]


def allocate_training_ids(task_ids: tuple[str, ...] | list[str]) -> Phase2Allocation:
    ordered = tuple(task_ids)
    if ordered != tuple(sorted(ordered)):
        raise ArcValidationError("training IDs must be in lexicographic order")
    if len(ordered) != len(set(ordered)):
        raise ArcValidationError("training IDs contain duplicates")
    exposed = tuple(task_id for task_id in ordered if task_id in FORBIDDEN_DECISION_OR_SEALED_IDS)
    clean = [task_id for task_id in ordered if task_id not in FORBIDDEN_DECISION_OR_SEALED_IDS]
    clean.sort(key=split_sort_key)
    development_count, decision_count, sealed_count = allocation_counts(len(clean))
    development = tuple(clean[:development_count])
    decision = tuple(clean[development_count : development_count + decision_count])
    sealed = tuple(clean[development_count + decision_count :])
    if len(sealed) != sealed_count:
        raise ArcValidationError("sealed allocation length mismatch")
    leaked = (set(decision) | set(sealed)) & set(FORBIDDEN_DECISION_OR_SEALED_IDS)
    if leaked:
        raise ArcValidationError("exposed IDs entered decision or sealed confirmation")
    return Phase2Allocation(
        development_ids=development + exposed,
        decision_ids=decision,
        sealed_ids=sealed,
        exposed_development_ids=exposed,
        clean_count=len(clean),
        development_count=len(development) + len(exposed),
        decision_count=len(decision),
        sealed_count=len(sealed),
    )


def task_list_payload(split_id: str, evidence_class: str, task_ids: list[str]) -> dict[str, object]:
    return {
        "evidence_class": evidence_class,
        "selection_rule_id": SPLIT_RULE_ID,
        "split_id": split_id,
        "task_ids": task_ids,
    }


def task_list_sha256(split_id: str, evidence_class: str, task_ids: tuple[str, ...] | list[str]) -> str:
    return content_sha256(
        "arc.task_list",
        SCHEMA_VERSION,
        task_list_payload(split_id, evidence_class, list(task_ids)),
    )
