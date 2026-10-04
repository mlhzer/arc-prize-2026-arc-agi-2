Read `START-HERE.md` and `ARC-AGI2-Phase0-Audit.md` completely before taking any action.

Treat `ARC-AGI2-Phase0-Audit.md` as the governing specification for this turn and execute the **authoritative Phase 0 only** against the current clean, committed `phase0-input` repository state.

This is an independent audit, not a request to confirm the existing plan. Re-derive conclusions from the current repository, the actual extracted official competition data, local reference/model resources, and current authoritative Kaggle/ARC Prize sources. Do not inherit, assume, or reproduce conclusions merely because they appeared in any earlier exploratory audit or planning discussion.

First establish the exact audit identity read-only: current HEAD, `phase0-input` tag, branch, working-tree status, configured remote, tracked-file set, ignore behavior, and `BOOTSTRAP-SHA256.json` integrity. Do not mutate Git in any way.

Then follow the inspection order and requirements in `ARC-AGI2-Phase0-Audit.md`. In particular:

- validate the actual six-file official data package, challenge/solution key alignment, grid/schema constraints, task/test-output counts, placeholder-test behavior, and `sample_submission.json`;
- verify current competition/runtime/submission/licensing constraints against authoritative current sources where available and report any conflict with saved local material;
- audit reference implementations strictly as quarantined research evidence, including provenance, licensing, contamination/exposure, embedded task IDs/targets, unsupported claims, and ideas that may or may not merit independent clean-room reimplementation;
- audit Candidate A and the model package/provenance assumptions without loading the large model or treating package integrity as GPU/ARC-quality evidence;
- statically audit `verify_hf_model_package.py` and `hf_causal_lm_gpu_benchmark.py`, including false-success conditions, path portability, offline behavior, model/package identity, failure semantics, device/offload assumptions, deterministic-repeat requirements, telemetry, and machine-readable provenance;
- challenge the proposed solver architecture, candidate contract, lineage model, pair-selection objective, evaluation design, model-selection protocol, Git/change-control strategy, reproducibility strategy, and Phase-1 boundary;
- perform an explicit **cross-document consistency audit** across `START-HERE.md`, `ARC-AGI2-Phase0-Audit.md`, `ARC-AGI2-Execution-Strategy.md`, `ARC-AGI2-Model-Selection-Protocol.md`, the repository-hygiene files, and both Python utilities. Flag stale terminology, contradictory policies, duplicated authority, underspecified contracts, assumptions that have drifted between documents, and recommendations that should be consolidated rather than silently reconciled;
- distinguish demo-consistency from evidence of generalization and scrutinize the separation between development, selection/checkpoint, sealed confirmation, public-evaluation/Kaggle evidence, and final/private evidence;
- identify not only missing safeguards, but also unnecessary abstractions or documentation/process overhead that would reduce iteration speed without improving correctness, scientific evidence, reproducibility, or competition performance.

The verified local Python environment is the repository-local .venv using Python 3.12.10. If Python is needed for permitted read-only inspection, invoke .venv\Scripts\python.exe explicitly rather than relying on ambient PATH. The ambient system `python` may resolve differently. If Python is genuinely needed for a permitted read-only inspection, invoke `.venv\Scripts\python.exe` explicitly rather than relying on ambient `PATH`. Do not install, upgrade, downgrade, remove, or otherwise mutate packages or environments.

For context only, a pre-audit strict CPU package check of Candidate A completed successfully with full-content fingerprint:

`39ade7f6b32ad5519f20d86526f3f307ccd951d27430f9b93c2ec87554e688ea`

Treat that only as user-supplied integrity/provenance evidence. It is not proof of Kaggle compatibility, GPU fit, legal eligibility, reasoning quality, or ARC performance. Independently audit whatever can be established within Phase-0 constraints.

Remain strictly read-only throughout Phase 0.

Do not create, modify, move, rename, or delete files.
Do not stage, commit, amend, tag, push, pull, fetch, switch branches, rewrite history, alter remotes, or change Git configuration.
Do not install or change packages.
Do not mutate the Python/CUDA environment.
Do not execute third-party code.
Do not perform large-model inference.
Do not begin implementation or Phase 1.

Classify material conclusions using the evidence categories required by the audit:
**CONFIRMED FACT**, **LOCAL-FILE OBSERVATION**, **INFERENCE**, **RECOMMENDATION**, or **UNKNOWN / REQUIRES TESTING**.

For every important issue, distinguish:
1. evidence/observation;
2. consequence or risk;
3. recommended action;
4. whether it is a **mandatory pre-Phase-1 correction**, a **later-phase requirement**, or an **optional improvement**.

Return the complete numbered Phase-0 response requested by `ARC-AGI2-Phase0-Audit.md`, including all 23 required sections/items. Give an explicit final verdict on whether the committed `phase0-input` baseline is suitable to remain the permanent root of project history.

Return the audit **in chat only**. Do not create an audit file during Phase 0.

Use precise technical language. No marketing, filler, exaggerated confidence, or unsupported claims. Do not call anything optimal, novel, state-of-the-art, or likely to win without evidence.

STOP after the Phase-0 audit and wait for my approval.
