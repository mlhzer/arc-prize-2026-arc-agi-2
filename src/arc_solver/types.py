"""Immutable ARC task and Phase-1 candidate records."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Mapping

from arc_solver.canon import (
    DOMAIN_EVALUATION,
    DOMAIN_GRID,
    DOMAIN_PREDICTION,
    DOMAIN_PROPOSAL,
    SCHEMA_VERSION,
    content_sha256,
)


TASK_ID_RE = re.compile(r"^[0-9a-f]{8}$")
MIN_DIM = 1
MAX_DIM = 30
MIN_COLOR = 0
MAX_COLOR = 9

PROPOSAL_KINDS = frozenset(
    {"program_ir", "structured_hypothesis", "direct_grid"}
)
RESULT_STATUSES = frozenset(
    {
        "success",
        "invalid_syntax",
        "invalid_grid",
        "timeout",
        "budget_exhausted",
        "backend_failure",
    }
)
ATTEMPT_ROLES = frozenset({"attempt_1", "attempt_2"})

Grid = tuple[tuple[int, ...], ...]
NamedPairs = tuple[tuple[str, Any], ...]


class ArcValidationError(ValueError):
    """Raised when ARC data violates a contract. Values are never coerced."""


def validate_task_id(task_id: Any, *, path: str = "task_id") -> str:
    if not isinstance(task_id, str) or TASK_ID_RE.fullmatch(task_id) is None:
        raise ArcValidationError(
            f"{path} must be a lowercase 8-character hexadecimal string"
        )
    return task_id


def validate_grid(value: Any, *, path: str = "grid") -> Grid:
    if isinstance(value, (str, bytes)) or not isinstance(value, (list, tuple)):
        raise ArcValidationError(f"{path} must be a rectangular list of lists")
    height = len(value)
    if height < MIN_DIM or height > MAX_DIM:
        raise ArcValidationError(f"{path} height must be in {MIN_DIM}..{MAX_DIM}")
    rows: list[tuple[int, ...]] = []
    width: int | None = None
    for row_index, row in enumerate(value):
        row_path = f"{path}[{row_index}]"
        if isinstance(row, (str, bytes)) or not isinstance(row, (list, tuple)):
            raise ArcValidationError(f"{row_path} must be a row")
        row_width = len(row)
        if row_width < MIN_DIM or row_width > MAX_DIM:
            raise ArcValidationError(
                f"{row_path} width must be in {MIN_DIM}..{MAX_DIM}"
            )
        if width is None:
            width = row_width
        elif row_width != width:
            raise ArcValidationError(f"{path} must be rectangular")
        cells: list[int] = []
        for column_index, cell in enumerate(row):
            if type(cell) is not int:
                raise ArcValidationError(
                    f"{row_path}[{column_index}] must be an integer color, not a boolean or other type"
                )
            if cell < MIN_COLOR or cell > MAX_COLOR:
                raise ArcValidationError(
                    f"{row_path}[{column_index}] must be in {MIN_COLOR}..{MAX_COLOR}"
                )
            cells.append(cell)
        rows.append(tuple(cells))
    return tuple(rows)


def grid_to_json(grid: Grid) -> list[list[int]]:
    checked = validate_grid(grid)
    return [list(row) for row in checked]


def grid_sha256(grid: Grid) -> str:
    return content_sha256(DOMAIN_GRID, SCHEMA_VERSION, grid_to_json(grid))


def _pairs(mapping: Mapping[str, Any] | NamedPairs, *, path: str) -> NamedPairs:
    if isinstance(mapping, tuple):
        items = mapping
    elif isinstance(mapping, Mapping):
        items = tuple(mapping.items())
    else:
        raise ArcValidationError(f"{path} must be a mapping of named values")
    names: list[str] = []
    normalized: list[tuple[str, Any]] = []
    for name, value in items:
        if not isinstance(name, str) or not name:
            raise ArcValidationError(f"{path} keys must be non-empty strings")
        if name in names:
            raise ArcValidationError(f"{path} contains duplicate key {name}")
        names.append(name)
        normalized.append((name, value))
    return tuple(sorted(normalized))


def _json_object(pairs: NamedPairs) -> dict[str, Any]:
    return {key: value for key, value in pairs}


@dataclass(frozen=True, slots=True)
class TrainPair:
    input: Grid
    output: Grid


@dataclass(frozen=True, slots=True)
class TestInput:
    input: Grid


@dataclass(frozen=True, slots=True)
class Task:
    """Challenge task. Test entries contain inputs only."""

    task_id: str
    train: tuple[TrainPair, ...]
    test: tuple[TestInput, ...]


@dataclass(frozen=True, slots=True)
class TaskSolutions:
    """Known test outputs, kept separate from :class:`Task`."""

    task_id: str
    outputs: tuple[Grid, ...]


@dataclass(frozen=True, slots=True)
class Proposal:
    schema_version: int
    proposal_id: str
    task_id: str
    test_index: int
    kind: str
    payload: Grid
    payload_sha256: str
    generator_id: str
    config_id: str
    model_profile_id: str | None
    prompt_profile_id: str | None
    parent_ids: tuple[str, ...]
    seed: int
    round: int
    budget: NamedPairs
    representation_version: str
    ir_version: str
    provenance: NamedPairs
    attempt_role: str
    algorithm: str
    algorithm_version: str


@dataclass(frozen=True, slots=True)
class CandidatePrediction:
    schema_version: int
    prediction_id: str
    task_id: str
    test_index: int
    grid: Grid
    grid_sha256: str
    source_proposal_id: str


@dataclass(frozen=True, slots=True)
class CandidateEvaluation:
    schema_version: int
    evaluation_id: str
    proposal_id: str
    prediction_id: str
    status: str
    demo_verification: None
    ranking_features: NamedPairs
    selected_attempt: str


def proposal_payload(proposal: Proposal) -> dict[str, Any]:
    return {
        "algorithm": proposal.algorithm,
        "algorithm_version": proposal.algorithm_version,
        "attempt_role": proposal.attempt_role,
        "budget": _json_object(proposal.budget),
        "config_id": proposal.config_id,
        "generator_id": proposal.generator_id,
        "ir_version": proposal.ir_version,
        "kind": proposal.kind,
        "model_profile_id": proposal.model_profile_id,
        "parent_ids": list(proposal.parent_ids),
        "payload": grid_to_json(proposal.payload),
        "payload_sha256": proposal.payload_sha256,
        "prompt_profile_id": proposal.prompt_profile_id,
        "provenance": _json_object(proposal.provenance),
        "representation_version": proposal.representation_version,
        "round": proposal.round,
        "schema_version": proposal.schema_version,
        "seed": proposal.seed,
        "task_id": proposal.task_id,
        "test_index": proposal.test_index,
    }


def make_direct_grid_proposal(
    *,
    task_id: str,
    test_index: int,
    grid: Grid,
    generator_id: str,
    config_id: str,
    seed: int,
    round_index: int,
    budget: Mapping[str, Any],
    representation_version: str,
    ir_version: str,
    provenance: Mapping[str, Any],
    attempt_role: str,
    algorithm: str,
    algorithm_version: str,
    parent_ids: tuple[str, ...] = (),
) -> Proposal:
    checked_id = validate_task_id(task_id)
    if type(test_index) is not int or test_index < 0:
        raise ArcValidationError("test_index must be a non-negative integer")
    checked_grid = validate_grid(grid)
    if attempt_role not in ATTEMPT_ROLES:
        raise ArcValidationError(f"unsupported attempt role: {attempt_role}")
    for label, text in (
        ("generator_id", generator_id),
        ("config_id", config_id),
        ("representation_version", representation_version),
        ("ir_version", ir_version),
        ("algorithm", algorithm),
        ("algorithm_version", algorithm_version),
    ):
        if not isinstance(text, str) or not text:
            raise ArcValidationError(f"{label} must be a non-empty string")
    if type(seed) is not int or type(round_index) is not int:
        raise ArcValidationError("seed and round must be integers")
    payload_hash = grid_sha256(checked_grid)
    proposal = Proposal(
        schema_version=SCHEMA_VERSION,
        proposal_id="",
        task_id=checked_id,
        test_index=test_index,
        kind="direct_grid",
        payload=checked_grid,
        payload_sha256=payload_hash,
        generator_id=generator_id,
        config_id=config_id,
        model_profile_id=None,
        prompt_profile_id=None,
        parent_ids=tuple(parent_ids),
        seed=seed,
        round=round_index,
        budget=_pairs(budget, path="budget"),
        representation_version=representation_version,
        ir_version=ir_version,
        provenance=_pairs(provenance, path="provenance"),
        attempt_role=attempt_role,
        algorithm=algorithm,
        algorithm_version=algorithm_version,
    )
    proposal_id = content_sha256(
        DOMAIN_PROPOSAL, SCHEMA_VERSION, proposal_payload(proposal)
    )
    return Proposal(
        schema_version=proposal.schema_version,
        proposal_id=proposal_id,
        task_id=proposal.task_id,
        test_index=proposal.test_index,
        kind=proposal.kind,
        payload=proposal.payload,
        payload_sha256=proposal.payload_sha256,
        generator_id=proposal.generator_id,
        config_id=proposal.config_id,
        model_profile_id=None,
        prompt_profile_id=None,
        parent_ids=proposal.parent_ids,
        seed=proposal.seed,
        round=proposal.round,
        budget=proposal.budget,
        representation_version=proposal.representation_version,
        ir_version=proposal.ir_version,
        provenance=proposal.provenance,
        attempt_role=proposal.attempt_role,
        algorithm=proposal.algorithm,
        algorithm_version=proposal.algorithm_version,
    )


def prediction_payload(prediction: CandidatePrediction) -> dict[str, Any]:
    return {
        "grid": grid_to_json(prediction.grid),
        "grid_sha256": prediction.grid_sha256,
        "schema_version": prediction.schema_version,
        "source_proposal_id": prediction.source_proposal_id,
        "task_id": prediction.task_id,
        "test_index": prediction.test_index,
    }


def make_prediction(proposal: Proposal) -> CandidatePrediction:
    if not isinstance(proposal, Proposal):
        raise ArcValidationError("prediction source must be a Proposal")
    if proposal.kind != "direct_grid":
        raise ArcValidationError("Phase 1 predictions require a direct_grid proposal")
    grid_hash = grid_sha256(proposal.payload)
    if grid_hash != proposal.payload_sha256:
        raise ArcValidationError("proposal payload hash does not match its grid")
    prediction = CandidatePrediction(
        schema_version=SCHEMA_VERSION,
        prediction_id="",
        task_id=proposal.task_id,
        test_index=proposal.test_index,
        grid=proposal.payload,
        grid_sha256=grid_hash,
        source_proposal_id=proposal.proposal_id,
    )
    prediction_id = content_sha256(
        DOMAIN_PREDICTION, SCHEMA_VERSION, prediction_payload(prediction)
    )
    return CandidatePrediction(
        schema_version=prediction.schema_version,
        prediction_id=prediction_id,
        task_id=prediction.task_id,
        test_index=prediction.test_index,
        grid=prediction.grid,
        grid_sha256=prediction.grid_sha256,
        source_proposal_id=prediction.source_proposal_id,
    )


def evaluation_payload(evaluation: CandidateEvaluation) -> dict[str, Any]:
    return {
        "demo_verification": evaluation.demo_verification,
        "prediction_id": evaluation.prediction_id,
        "proposal_id": evaluation.proposal_id,
        "ranking_features": _json_object(evaluation.ranking_features),
        "schema_version": evaluation.schema_version,
        "selected_attempt": evaluation.selected_attempt,
        "status": evaluation.status,
    }


def make_evaluation(
    *,
    proposal: Proposal,
    prediction: CandidatePrediction,
    status: str,
    selected_attempt: str,
    exact_match: int,
) -> CandidateEvaluation:
    if status not in RESULT_STATUSES:
        raise ArcValidationError(f"unsupported evaluation status: {status}")
    if selected_attempt not in ATTEMPT_ROLES:
        raise ArcValidationError(f"unsupported selected attempt: {selected_attempt}")
    if prediction.source_proposal_id != proposal.proposal_id:
        raise ArcValidationError("evaluation prediction does not cite its proposal")
    if type(exact_match) is not int or exact_match not in (0, 1):
        raise ArcValidationError("exact_match must be 0 or 1")
    evaluation = CandidateEvaluation(
        schema_version=SCHEMA_VERSION,
        evaluation_id="",
        proposal_id=proposal.proposal_id,
        prediction_id=prediction.prediction_id,
        status=status,
        demo_verification=None,
        ranking_features=(("exact_match", exact_match),),
        selected_attempt=selected_attempt,
    )
    evaluation_id = content_sha256(
        DOMAIN_EVALUATION, SCHEMA_VERSION, evaluation_payload(evaluation)
    )
    return CandidateEvaluation(
        schema_version=evaluation.schema_version,
        evaluation_id=evaluation_id,
        proposal_id=evaluation.proposal_id,
        prediction_id=evaluation.prediction_id,
        status=evaluation.status,
        demo_verification=None,
        ranking_features=evaluation.ranking_features,
        selected_attempt=evaluation.selected_attempt,
    )
