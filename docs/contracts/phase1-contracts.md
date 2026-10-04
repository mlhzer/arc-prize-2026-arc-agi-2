# Phase-1 contracts

These contracts define only what the approved smallest Phase-1 milestone
needs. They are not a future full-solver design.

Authority for live competition facts:
`docs/sources/competition-constraints.md`.
Authority for evidence classes:
`docs/evaluation-policy.md`.

## Phase-1 boundary

A reproducible model-free end-to-end baseline that:

1. validates challenge and solution JSON into typed immutable structures;
2. implements official output-level pass@2 scoring;
3. writes and strictly validates `submission.json`;
4. implements identity plus one distinct deterministic fallback;
5. implements minimal immutable candidate/evaluation records;
6. provides synthetic tests plus optional ignored official-data integration;
7. executes one frozen development run and emits a reproducible compact
   evidence record.

Exit criterion:

One clean local command loads a configured development split, produces two
valid attempts for every output, scores available labels exactly, and records
reproducible evidence.

Out of scope for Phase 1:

- object extraction
- broad DSL development
- model adapters
- GPU / model inference
- model tournament
- structured repair
- router / ensemble
- Kaggle deployment
- paper writing

## Task

Immutable validated task record.

Required fields:

- `task_id`: lowercase 8-character hexadecimal string
- `train`: ordered demonstration pairs, each `{input, output}`
- `test`: ordered test inputs, each `{input}`

A grid is valid only when it is a nonempty rectangular list-of-lists, each
cell is an integer and not a boolean, each value is in `0..9`, and each
dimension is in `1..30`.

Challenge test examples must not contain outputs.

## Proposal

Immutable generator output. Evaluation state is never written back into a
proposal. A later repair, if one exists in a later phase, creates a child
proposal.

Required fields:

- `schema_version`
- `proposal_id`
- `task_id`
- `test_index` (optional; omitted for task-level proposals)
- `kind`: `program_ir` | `structured_hypothesis` | `direct_grid`
- `payload` or `payload_ref`
- `payload_sha256`
- `generator_id` / `config_id`
- `model_profile_id` (optional; unused in Phase 1)
- `prompt_profile_id` (optional; unused in Phase 1)
- `parent_ids`
- `seed`
- `round`
- `budget`: object with explicitly named units, for example
  `{ "candidates": 2, "cpu_seconds": 1.0 }`
- `representation_version` / `ir_version`
- `provenance` / `exposure` flags

Do not implement `semantic_id` in Phase 1.

`direct_grid` proposals are first-class. They may not claim demonstration
consistency unless a task-level process is also evaluated
leave-one-demo-out. Exact demo fit is a filter or feature, not proof of
generalization.

Executable hypotheses, when added later, run only through a restricted
interpreter. Unrestricted generated Python is forbidden.

## CandidatePrediction

Exactly one valid grid for one `(task_id, test_index)`.

Required fields:

- `prediction_id`
- `task_id`
- `test_index`
- `grid`
- `grid_sha256`
- `source_proposal_id` or `source_fallback_id`

## CandidateEvaluation

Separate immutable verification or ranking record. Never mutate `Proposal`
to add evaluation state.

Required fields:

- `evaluation_id`
- `proposal_id` and/or `prediction_id`
- `status`
- `demo_verification` when applicable
- `ranking_features` when applicable
- `selected_attempt` when the prediction is written to a submission

## Result / status vocabulary

- `success`
- `invalid_syntax`
- `invalid_grid`
- `timeout`
- `budget_exhausted`
- `backend_failure`

## Canonical JSON and hashing

Use UTF-8 JSON with `sort_keys=True`, separators `(",", ":")`,
`ensure_ascii=False`, and `allow_nan=False`.

Hash domain and schema version must be part of the hashed payload so IDs
from different schemas cannot collide. Preferred form:

```text
sha256( "<domain>:<schema_version>:" + canonical_json_bytes )
```

Example domains: `arc.proposal`, `arc.prediction`, `arc.evaluation`,
`arc.grid`, `arc.task_list`.

IDs derived from content must be reproducible from the canonical payload.
Random or host-specific fields stay outside the identity hash.

## Scoring

Scoring unit: one task test output.

Exactly two attempts are scored. Success is 1 if either attempt exactly
equals the known solution, otherwise 0.

Multi-test order is the challenge `test` order. The official score is the
mean of per-output scores over the evaluated outputs.

Whole-task success is diagnostic only.

## Submission

A valid `submission.json`:

- is a JSON object keyed by challenge task ID;
- contains every required challenge task ID;
- has, for each task, a list whose length equals that task's test-input
  count, in test-input order;
- has exactly `attempt_1` and `attempt_2` on every element;
- contains only valid ARC grids.

Phase 1 must write this file and reject any violation.

## Minimal run / evidence record

Phase 1 needs a compact claim-bearing record, not a universal event graph.

When the first real run exists, store:

```text
experiments/definitions/<experiment_id>.yaml
evidence/runs/<run_id>/manifest.json
evidence/runs/<run_id>/metrics.json
evidence/runs/<run_id>/artifact-index.json
```

Raw predictions, logs, and bulky artifacts go under ignored
`local-artifacts/<run_id>/`.

Minimum manifest fields:

- `schema_version`, `run_id`, `experiment_id`
- `status` and failure category
- start/end UTC
- parent/baseline run IDs when applicable
- Git commit, dirty flag, code-bundle hash
- hypothesis, baseline, intervention
- config ID/path/hash
- data-package ID and the six official file hashes when official data are used
- split ID and ordered task-list hash/count
- exposure-ledger version/hash
- solver/representation/metric versions
- seeds and determinism policy
- explicitly named budgets
- environment identity sufficient to reproduce the local CPU run
- primary and diagnostic metrics with denominators
- logical artifact paths, sizes, and hashes

Cited records are append-only. Corrections create a superseding run.
