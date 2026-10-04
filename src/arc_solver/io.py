"""Strict challenge and solution loaders.

Challenge loading never accepts test outputs. Solution loading is a separate
entry point so prediction code does not receive labels through the task type.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from arc_solver.types import (
    ArcValidationError,
    Grid,
    Task,
    TaskSolutions,
    TestInput,
    TrainPair,
    validate_grid,
    validate_task_id,
)


def _reject_constant(constant: str) -> None:
    raise ArcValidationError(f"non-finite JSON constant is not allowed: {constant}")


def parse_json_value(text: str, *, path: str) -> Any:
    def pairs_hook(pairs: list[tuple[Any, Any]]) -> dict[str, Any]:
        document: dict[str, Any] = {}
        for key, value in pairs:
            if not isinstance(key, str):
                raise ArcValidationError(f"{path}: JSON object keys must be strings")
            if key in document:
                raise ArcValidationError(f"{path}: duplicate JSON key {key}")
            document[key] = value
        return document

    try:
        return json.loads(
            text,
            object_pairs_hook=pairs_hook,
            parse_constant=_reject_constant,
        )
    except ArcValidationError:
        raise
    except json.JSONDecodeError as exc:
        raise ArcValidationError(f"{path}: invalid JSON: {exc.msg}") from exc
    except UnicodeError as exc:
        raise ArcValidationError(f"{path}: invalid text encoding") from exc


def read_json_bytes(data: bytes, *, path: str) -> Any:
    if data.startswith(b"\xef\xbb\xbf"):
        raise ArcValidationError(f"{path}: UTF-8 BOM is not allowed")
    try:
        text = data.decode("utf-8")
    except UnicodeError as exc:
        raise ArcValidationError(f"{path}: file is not UTF-8") from exc
    return parse_json_value(text, path=path)


def read_json_file(path: Path) -> Any:
    return read_json_bytes(path.read_bytes(), path=path.name)


def _require_object(value: Any, *, path: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ArcValidationError(f"{path} must be a JSON object")
    return value


def _train_pair(value: Any, *, path: str) -> TrainPair:
    raw = _require_object(value, path=path)
    if set(raw) != {"input", "output"}:
        raise ArcValidationError(f"{path} must contain exactly input and output")
    return TrainPair(
        input=validate_grid(raw["input"], path=f"{path}.input"),
        output=validate_grid(raw["output"], path=f"{path}.output"),
    )


def _test_input(value: Any, *, path: str) -> TestInput:
    raw = _require_object(value, path=path)
    if set(raw) != {"input"}:
        raise ArcValidationError(
            f"{path} must contain input only; challenge test outputs are not allowed"
        )
    return TestInput(input=validate_grid(raw["input"], path=f"{path}.input"))


def task_from_challenge(task_id: str, value: Any) -> Task:
    checked_id = validate_task_id(task_id)
    raw = _require_object(value, path=checked_id)
    if set(raw) != {"train", "test"}:
        raise ArcValidationError(f"{checked_id} must contain exactly train and test")
    train_raw = raw["train"]
    test_raw = raw["test"]
    if not isinstance(train_raw, list) or not train_raw:
        raise ArcValidationError(f"{checked_id}.train must be a non-empty list")
    if not isinstance(test_raw, list) or not test_raw:
        raise ArcValidationError(f"{checked_id}.test must be a non-empty list")
    train = tuple(
        _train_pair(item, path=f"{checked_id}.train[{index}]")
        for index, item in enumerate(train_raw)
    )
    test = tuple(
        _test_input(item, path=f"{checked_id}.test[{index}]")
        for index, item in enumerate(test_raw)
    )
    return Task(task_id=checked_id, train=train, test=test)


def tasks_from_document(value: Any, *, path: str = "challenges") -> tuple[Task, ...]:
    document = _require_object(value, path=path)
    if not document:
        raise ArcValidationError(f"{path} must contain at least one task")
    return tuple(
        task_from_challenge(task_id, raw) for task_id, raw in document.items()
    )


def solutions_from_document(value: Any, *, path: str = "solutions") -> tuple[TaskSolutions, ...]:
    document = _require_object(value, path=path)
    if not document:
        raise ArcValidationError(f"{path} must contain at least one task")
    records: list[TaskSolutions] = []
    for task_id, raw_outputs in document.items():
        checked_id = validate_task_id(task_id, path=f"{path} key")
        if not isinstance(raw_outputs, list) or not raw_outputs:
            raise ArcValidationError(f"{checked_id} solutions must be a non-empty list")
        outputs: list[Grid] = []
        for index, raw_grid in enumerate(raw_outputs):
            outputs.append(validate_grid(raw_grid, path=f"{checked_id}.solution[{index}]"))
        records.append(TaskSolutions(task_id=checked_id, outputs=tuple(outputs)))
    return tuple(records)


def align_tasks_and_solutions(
    tasks: tuple[Task, ...] | list[Task],
    solutions: tuple[TaskSolutions, ...] | list[TaskSolutions],
) -> None:
    task_ids = [task.task_id for task in tasks]
    solution_ids = [item.task_id for item in solutions]
    if task_ids != solution_ids:
        raise ArcValidationError(
            "challenge and solution task IDs or order do not match"
        )
    for task, solution in zip(tasks, solutions, strict=True):
        if len(solution.outputs) != len(task.test):
            raise ArcValidationError(
                f"{task.task_id} solution count does not match test-input count"
            )


def load_challenge_file(path: Path) -> tuple[Task, ...]:
    return tasks_from_document(read_json_file(path), path=path.name)


def load_solution_file(path: Path) -> tuple[TaskSolutions, ...]:
    return solutions_from_document(read_json_file(path), path=path.name)
