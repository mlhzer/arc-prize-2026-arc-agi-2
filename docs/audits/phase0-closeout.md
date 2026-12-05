# Phase-0 closeout decision record

Status: approved PRE-P1 correction pass.
Date: 2026-10-04
Scope: policy, provenance, evaluation, structure, and evidence-management
alignment only. This record does not implement Phase 1.

Immutable references:

- `phase0-input` = `b83c3b5f44dfc1a2b755ae1fb2188945c5e0bbbd`
- evidence preservation commit parent: `a6a0cd33480e4758afda83a3ef7473ca55ebb2d9`
- `docs/audits/phase0-audit-request.md`
- `docs/audits/phase0-audit-result.md`

`BOOTSTRAP-SHA256.json` remains historical Phase-0-input fingerprint evidence.
It is not a live inventory of the current repository and must not be regenerated.

This single record is the Phase-0 decision register. Individual ADR files are
not created at this stage.

## Disposition of mandatory PRE-P1 findings

Statuses used below: `COMPLETED`, `ACCEPTED`, `ACCEPTED WITH MODIFICATION`,
`DEFERRED TO REQUIRED LATER GATE`, `REJECTED WITH RATIONALE`.

### 1. Authoritative audit preservation

Status: `COMPLETED`.

The exact Phase-0 request and read-only report are preserved under
`docs/audits/`. They are immutable evidence and must not be edited.

### 2. Single authoritative current competition/source ledger

Status: `ACCEPTED`.

Live time-sensitive competition facts are recorded in
`docs/sources/competition-constraints.md`. Other documents link there instead
of duplicating volatile rules.

### 3. Static-grid versus stale interactive wording; Solution Writeup versus Paper Prize

Status: `ACCEPTED`.

ARC-AGI-2 is the static-grid track. Interactive-environment wording belongs to
ARC-AGI-3. The ARC-AGI-2 Solution Writeup prize is distinct from the separate
Paper Prize.

### 4. Strategy and model-selection documents are not live-rule authorities

Status: `ACCEPTED`.

`ARC-AGI2-Execution-Strategy.md` is a research/engineering roadmap and
hypothesis. `ARC-AGI2-Model-Selection-Protocol.md` is a later-phase
experimental protocol. Neither is authority for live competition rules.

### 5. Evaluation terminology and exposure transitions

Status: `ACCEPTED`.

Canonical evidence classes and transitions are defined in
`docs/evaluation-policy.md`.

### 6. Official-data source/hash manifest and contamination/exposure ledger

Status: `ACCEPTED`.

See `docs/sources/data-source-manifest.json` and `docs/exposure-ledger.md`.
Raw competition data remains untracked.

### 7. Project and third-party licensing policy

Status: `ACCEPTED WITH MODIFICATION`.

- Original project-authored code and methods use MIT-0 unless otherwise
  explicitly noted.
- External competition data, model artifacts, reference implementations, and
  other third-party material are not relicensed by this repository.
- Unresolved official host-rule/licensing conflicts are retained explicitly
  in `docs/sources/competition-constraints.md` and `THIRD_PARTY.md`.
- MIT-0 does not by itself resolve every future prize or winner obligation.

### 8. Minimal Phase-1 contracts

Status: `ACCEPTED`.

The four-concept contract (`Task`, `Proposal`, `CandidatePrediction`,
`CandidateEvaluation`) plus scoring, submission, and minimal run-record
semantics are defined in `docs/contracts/phase1-contracts.md`.
`semantic_id` is not implemented.

### 9. Narrow Phase 1 to the approved model-free milestone

Status: `ACCEPTED`.

Phase 1 is exactly the model-free baseline recorded in
`docs/contracts/phase1-contracts.md`. Object extraction, DSL expansion, model
adapters, GPU inference, tournaments, repair, routing, Kaggle deployment, and
paper writing remain out of scope.

### 10. Evidence retention versus ignore policy

Status: `ACCEPTED`.

Track compact claim-bearing evidence under `evidence/runs/` when created.
Ignore raw, heavy, secret, and local artifacts, including `local-artifacts/`.

### 11. Stable root utility locations and explicit local interpreter

Status: `ACCEPTED`.

`verify_hf_model_package.py` and `hf_causal_lm_gpu_benchmark.py` remain at
repository root. Local examples invoke the repository-local Python 3.12
interpreter.

### 12. `BOOTSTRAP-SHA256.json` regeneration

Status: `ACCEPTED WITH MODIFICATION`.

The audit recommended regenerating the manifest after canonical-file
corrections. That recommendation is modified: the file is frozen permanently
as fingerprint evidence for the exact bootstrap inputs audited at
`phase0-input`. Later current files are expected not to match it.

### 13. Current utility evidence claims

Status: `ACCEPTED`.

Both utilities are pre-hardening and non-decision-grade until their later
mandatory hardening gates are completed. This closeout only corrects
misleading evidence terminology; it does not redesign runtime behavior.

## Mandatory later gates

These remain required later and are not completed by this closeout:

- Harden `verify_hf_model_package.py` before treating package PASS or
  fingerprints as evidence gates.
- Harden `hf_causal_lm_gpu_benchmark.py` before any GPU evidence is used for
  infrastructure decisions.
- Obtain written clarification of model/weight eligibility, including the
  OSAID/open-weight wording versus the pretrained-model carve-out.
- Obtain written clarification of prize-name and >=85% bonus conflicts, and
  of licensing wording that does not align exactly across official pages.
- Perform Candidate A Kaggle Stage A after the hardened utilities exist.
- Freeze Stage-B model-tournament metrics, budgets, and task lists before
  comparing models.
- Establish full offline clean-room submission evidence before a scored
  final/release submission.

## Authority hierarchy after closeout

1. Immutable Phase-0 request/result evidence.
2. This closeout record for approved PRE-P1 decisions.
3. `docs/sources/competition-constraints.md` for live competition facts.
4. `docs/evaluation-policy.md` for evidence terminology.
5. `docs/contracts/phase1-contracts.md` for Phase-1 contracts.
6. `docs/sources/data-source-manifest.json` and `docs/exposure-ledger.md`
   for data identity and contamination history.
7. `ARC-AGI2-Model-Selection-Protocol.md` as a later-phase protocol.
8. `ARC-AGI2-Execution-Strategy.md` as a roadmap/hypothesis.
9. `START-HERE.md` as navigation.
10. Utilities as implementations, never policy authorities.
11. `BOOTSTRAP-SHA256.json` as historical Phase-0-input integrity evidence
    only.
