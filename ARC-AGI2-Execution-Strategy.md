# ARC-AGI-2 Engineering & Research Strategy

STATUS: research/engineering roadmap and hypothesis.
This file is not authority for live competition rules, evidence terminology,
or Phase-1 contracts.

Live competition facts: `docs/sources/competition-constraints.md`
Evidence terminology: `docs/evaluation-policy.md`
Phase-1 contracts and boundary: `docs/contracts/phase1-contracts.md`
Approved decisions: `docs/audits/phase0-closeout.md`

## 1. Core decision

The currently opened repository root is `WORKSPACE_ROOT`.

Local Windows + Cursor + the private Git repository are the development
source of truth. Tracked files must use project-relative paths.

Do not run large CUDA-oriented checkpoints on Intel Iris Xe. Build and test
model-independent ARC machinery locally. Execute model inference only in an
NVIDIA environment.

Use Kaggle as the first authoritative GPU environment. Add external NVIDIA
compute only when iteration throughput becomes a real bottleneck.

The system is model-agnostic at its contract boundary, not at every
implementation detail.

## 2. Environment roles

### Local Windows / Cursor

Repository, Git, I/O, scoring, submission formatting, deterministic
generators, tests, and compact evidence records. The ARC core should run
without Torch/Transformers.

### NVIDIA development — optional

Repeated model experiments only when justified. Provider-specific APIs must
not leak into ARC core logic.

### Kaggle — authoritative for runtime

Checkpoint/package compatibility, load/VRAM/throughput, offline
dependencies, and competition rerun/submission behavior. Current accelerator
details live in the competition ledger, not in this roadmap.

## 3. Stable solver boundary

Later phases may attach generators behind a narrow interface. Phase 1 does
not implement model adapters.

Conceptual later boundary:

    generator(task_context, budget) -> Proposal batch
    optional ModelAdapter(profile) -> raw generations -> Proposal batch

Local backends: deterministic generator, recorded fixtures, explicit
failure/mock backends. Do not fake model behavior locally. Do not build a
universal loader.

## 4. Normalized candidate contract

Use the four-concept contract in `docs/contracts/phase1-contracts.md`:

- `Task`
- `Proposal` (`program_ir` | `structured_hypothesis` | `direct_grid`)
- `CandidatePrediction`
- `CandidateEvaluation`

Do not implement `semantic_id` in Phase 1. Never mutate a proposal to store
evaluation state. Never execute unrestricted generated Python.

## 5. Model identity layers

Keep these separate when models are introduced later:

- immutable artifact manifest
- immutable inference profile
- host-specific runtime binding
- run manifests that reference the profile

Do not store measured results or experiment IDs inside an immutable profile.
Qwen2.5-Coder-14B-Instruct-AWQ is Candidate A, not the assumed winner.

## 6. Model selection

Later-phase only. Follow `ARC-AGI2-Model-Selection-Protocol.md` after the
required hardening and eligibility gates. Select on reproducible
decision-set or sealed-confirmation contribution under comparable compute.

## 7. Research hypothesis

    task
    -> raw + optional later structural representation
    -> deterministic search and/or model proposals
    -> normalized Proposal
    -> restricted execution when applicable
    -> exact demonstration verification
    -> structured counterexample
    -> targeted repair/search
    -> ranking + diversity
    -> attempt_1 + attempt_2

This is a hypothesis, not doctrine. Phase 1 implements only identity plus
one distinct deterministic fallback.

## 8. Evaluation

Use the six evidence classes in `docs/evaluation-policy.md`. Do not call a
repeatedly inspected set untouched. Exact split sizes belong in versioned
configs.

Primary metric: official exact success per task test output under pass@2.

## 9. Two-attempt selection

Pair selection is a later ablation, not a Phase-1 requirement. Attempt order
does not affect the official score.

## 10. Result provenance

Claim-bearing runs use compact tracked records under `evidence/runs/` and
raw artifacts under ignored `local-artifacts/`. Required fields are defined
in `docs/contracts/phase1-contracts.md`. Git history is not a substitute for
experiment records.

## 11. Change control

Keep active canonical filenames stable. Git commits and tags are the version
history. `BOOTSTRAP-SHA256.json` remains historical `phase0-input` evidence
and is not regenerated.

## 12. Repository growth

Do not create empty architecture directories. Grow only when the next
milestone creates real files.

Utilities remain at repository root:

- `verify_hf_model_package.py`
- `hf_causal_lm_gpu_benchmark.py`

Phase 1 will create `src/arc_solver/`, `tests/`, `configs/`,
`experiments/definitions/`, and `evidence/runs/` when implementation starts.
`local-artifacts/` remains ignored.

## 13. Phase gates

### Phase 0 — complete

Authoritative audit preserved. Approved PRE-P1 corrections applied at
`phase0-complete`.

### Phase 1 — model-free baseline

Exactly the milestone in `docs/contracts/phase1-contracts.md`.
No object extraction, DSL, adapters, GPU inference, tournament, repair,
routing, Kaggle deployment, or paper writing.

### Later phases

GPU infrastructure measurement, model tournament, hybrid solver, research
ablations, runtime/multi-GPU work, and submission hardening remain later.
The current utilities are pre-hardening and not decision-grade until their
hardening gates complete.

## 14. Scored-submission discipline

Do not use a daily scored submission as a hardware smoke test. Public
leaderboard feedback is sparse external evidence, not the development loop.

## 15. Final repository goal

A repository whose claims are easy to audit and reproduce. Retain a
component only when evidence justifies it.
