"""Deterministic submission writer and strict validator."""

from __future__ import annotations

import json
from typing import Any, Mapping, Sequence

from arc_solver.io import parse_json_value
from arc_solver.types import ArcValidationError, Grid, Task, grid_to_json, validate_grid


ATTEMPT_FIELDS = frozenset({"attempt_1", "attempt_2"})


def build_submission(
    tasks: Sequence[Task],
    attempts: Mapping[tuple[str, int], tuple[Grid, Grid]],
) -> dict[str, list[dict[str, list[list[int]]]]]:
    if not tasks:
        raise ArcValidationError("submission requires at least one challenge task")
    document: dict[str, list[dict[str, list[list[int]]]]] = {}
    seen: set[str] = set()
    for task in tasks:
        if task.task_id in seen:
            raise ArcValidationError(f"duplicate challenge task ID: {task.task_id}")
        seen.add(task.task_id)
        rows: list[dict[str, list[list[int]]]] = []
        for index, _test in enumerate(task.test):
            key = (task.task_id, index)
            if key not in attempts:
                raise ArcValidationError(
                    f"{task.task_id} test {index} is missing attempts"
                )
            attempt_1, attempt_2 = attempts[key]
            rows.append(
                {
                    "attempt_1": grid_to_json(validate_grid(attempt_1)),
                    "attempt_2": grid_to_json(validate_grid(attempt_2)),
                }
            )
        document[task.task_id] = rows
    return document


def serialize_submission(document: Mapping[str, Any]) -> bytes:
    """Serialize in the mapping's explicit key order, without sorting task IDs."""

    text = json.dumps(
        document,
        indent=2,
        ensure_ascii=False,
        allow_nan=False,
    )
    return (text + "\n").encode("utf-8")


def submission_from_bytes(data: bytes, *, path: str = "submission.json") -> Any:
    if data.startswith(b"\xef\xbb\xbf"):
        raise ArcValidationError(f"{path}: UTF-8 BOM is not allowed")
    try:
        text = data.decode("utf-8")
    except UnicodeError as exc:
        raise ArcValidationError(f"{path}: file is not UTF-8") from exc
    return parse_json_value(text, path=path)


def validate_submission(document: Any, tasks: Sequence[Task]) -> None:
    if not isinstance(document, dict):
        raise ArcValidationError("submission must be a JSON object")
    if not tasks:
        raise ArcValidationError("submission validation requires challenge tasks")
    expected_ids = [task.task_id for task in tasks]
    actual_ids = list(document)
    if len(actual_ids) != len(set(actual_ids)):
        raise ArcValidationError("submission contains duplicate task IDs")
    missing = [task_id for task_id in expected_ids if task_id not in document]
    extra = [task_id for task_id in actual_ids if task_id not in set(expected_ids)]
    if missing or extra or actual_ids != expected_ids:
        raise ArcValidationError(
            "submission task IDs must match the required challenge order exactly"
        )
    for task in tasks:
        rows = document[task.task_id]
        if not isinstance(rows, list) or len(rows) != len(task.test):
            raise ArcValidationError(
                f"{task.task_id} must contain one output element per test input"
            )
        for index, row in enumerate(rows):
            row_path = f"{task.task_id}[{index}]"
            if not isinstance(row, dict) or set(row) != ATTEMPT_FIELDS:
                raise ArcValidationError(
                    f"{row_path} must contain exactly attempt_1 and attempt_2"
                )
            validate_grid(row["attempt_1"], path=f"{row_path}.attempt_1")
            validate_grid(row["attempt_2"], path=f"{row_path}.attempt_2")
