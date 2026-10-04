"""Deterministic Phase-1 development-split selection.

The split is a training-derived development set. It is not sealed, not the
official public evaluation set, and not evidence of generalization.

Rule ``phase1-dev-train-lex-min32-multitest-v1``:

1. Read training challenge task IDs in lexicographic order.
2. Drop the Phase-0 explicit-target IDs ``00576224`` and ``0d3d703e``.
3. Take the shortest remaining prefix with at least 32 tasks and at least
   one multi-test task.

Special-handling IDs may remain. They are flagged and do not make this set
eligible for a sealed or clean-generalization claim.
"""

from __future__ import annotations

from arc_solver.types import ArcValidationError, Task


SPLIT_RULE_ID = "phase1-dev-train-lex-min32-multitest-v1"
MIN_DEVELOPMENT_TASKS = 32
MIN_MULTI_TEST_TASKS = 1

# explicit_target rows in docs/exposure-ledger.md, schema version 1.
EXPLICIT_TARGET_TASK_IDS = ("00576224", "0d3d703e")

# special_handling rows in docs/exposure-ledger.md, schema version 1.
SPECIAL_HANDLING_TASK_IDS = frozenset(
    {
        "007bbfb7",
        "00d62c1b",
        "070dd51e",
        "08ed6ac7",
        "0934a4d8",
        "0c786b71",
        "0ca9ddb6",
        "12997ef3",
        "1cf80156",
        "1e0a9b12",
        "36a08778",
        "981571dc",
        "aa4ec2a5",
    }
)


def select_phase1_development_tasks(tasks: tuple[Task, ...] | list[Task]) -> tuple[Task, ...]:
    ordered_ids = [task.task_id for task in tasks]
    if ordered_ids != sorted(ordered_ids):
        raise ArcValidationError(
            "development selection requires lexicographically ordered training task IDs"
        )
    excluded = set(EXPLICIT_TARGET_TASK_IDS)
    filtered = [task for task in tasks if task.task_id not in excluded]
    if len(filtered) < MIN_DEVELOPMENT_TASKS:
        raise ArcValidationError(
            "not enough training tasks remain after explicit-target exclusion"
        )
    for end in range(MIN_DEVELOPMENT_TASKS, len(filtered) + 1):
        prefix = filtered[:end]
        multi = sum(1 for task in prefix if len(task.test) > 1)
        if multi >= MIN_MULTI_TEST_TASKS:
            return tuple(prefix)
    raise ArcValidationError(
        "development selection found no prefix with the required multi-test task"
    )


def special_handling_ids(task_ids: tuple[str, ...] | list[str]) -> tuple[str, ...]:
    return tuple(task_id for task_id in task_ids if task_id in SPECIAL_HANDLING_TASK_IDS)
