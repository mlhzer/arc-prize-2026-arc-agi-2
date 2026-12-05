# START HERE — ARC Prize 2026 / ARC-AGI-2

Readers who want the project, the scores, and how to run the tests should
start at `README.md` and `docs/results.md`.

This file is the workspace engineering guide. Phase 0 is complete. Do not
rerun Phase 0 as though it had never occurred. Phase 1 implementation begins
only after the `phase0-complete` tag exists.

## AI handoff

A newly connected coding session can read `AI-ONBOARDING.md` after the
README. That file is an internal handoff. It is not the public results page.
The engineering guidance in this document remains in force.

## Path policy

Treat the currently opened repository root as `WORKSPACE_ROOT`.
Tracked project files must not depend on a developer-specific absolute path.
Use project-relative paths wherever possible.

Remote repository:

    mlhzer/arc-prize-2026-arc-agi-2

## Current authorities

- Immutable Phase-0 evidence:
  `docs/audits/phase0-audit-request.md`
  `docs/audits/phase0-audit-result.md`
- Approved PRE-P1 decisions: `docs/audits/phase0-closeout.md`
- Live competition facts: `docs/sources/competition-constraints.md`
- Evidence terminology: `docs/evaluation-policy.md`
- Phase-1 contracts and boundary: `docs/contracts/phase1-contracts.md`
- Official local data identity: `docs/sources/data-source-manifest.json`
- Contamination history: `docs/exposure-ledger.md`
- Current project state and next gate: `docs/research/ARC_PROJECT_STATE.md`
- AI handoff and cross-model continuation: `AI-ONBOARDING.md`

Tags `phase1-baseline` and `phase2-transform-search` are existing historical
markers. They do not prove that Candidate A has passed qualification or
achieved an ARC-AGI-2 score.

`ARC-AGI2-Phase0-Audit.md` is the historical audit specification.
`ARC-AGI2-Execution-Strategy.md` is a roadmap/hypothesis.
`ARC-AGI2-Model-Selection-Protocol.md` is a later-phase protocol.

## Historical Phase-0-input fingerprint

`BOOTSTRAP-SHA256.json` is frozen historical evidence for the exact bootstrap
inputs audited at the immutable `phase0-input` tag:

    b83c3b5f44dfc1a2b755ae1fb2188945c5e0bbbd

It is not a live inventory of the current repository and must not be
regenerated. Later current files are expected not to match it.

## Local-only resources

These may exist locally and remain outside Git:

- `Data/arc-prize-2026-arc-agi-2-data/`
- `Models/`
- `Codes/`
- `Rules/`
- `Overview/`
- `Leaderboard/`
- `.venv/`
- `local-artifacts/`

Expected official data filenames are listed in
`docs/sources/data-source-manifest.json`.

## Environment policy

Create the local `.venv` fresh at this workspace path with Python 3.12.
Do not move or reuse an old virtual environment across workspace paths.

Do not install CUDA, AutoAWQ, bitsandbytes, vLLM, flash-attn, or other GPU
packages on a CPU development machine merely for completeness.

Invoke the repository-local interpreter explicitly:

    .\.venv\Scripts\python.exe

The ambient system `python` may resolve differently.

## Model package check

`verify_hf_model_package.py` is a pre-hardening structural/provenance utility.
A PASS is limited to the checks actually performed. It does not establish
inference compatibility, Kaggle fit, legal eligibility, or ARC quality.

Example:

```powershell
.\.venv\Scripts\python.exe verify_hf_model_package.py `
  --model-dir "Models/qwen2.5_14b_4bit" `
  --expect-model-type qwen2 `
  --expect-architecture Qwen2ForCausalLM `
  --expect-quantization awq `
  --source-revision eb3172f06a6d6b3a15f08947b0668d782e4d2d2c
```

`--hash-weights` hashes selected package metadata/artifacts plus indexed
weight contents. That is not a complete whole-package fingerprint.

`hf_causal_lm_gpu_benchmark.py` is pre-hardening infrastructure measurement
code. Its output is not decision-grade until the later hardening gate.

## Change control

Keep canonical filenames stable. Git commits and tags are the version history.

Important solver/model prompts are versioned as experiment or configuration
artifacts. Material AI-assisted audits and architecture decisions may be
preserved selectively. Routine debug chat is not a research artifact.
