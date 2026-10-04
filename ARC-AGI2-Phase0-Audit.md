STATUS NOTICE — Phase 0 has completed.
This file is the historical Phase-0 audit specification. It is not the live
authority for current competition facts, evaluation terminology, or Phase-1
contracts.

Exact audit request and result are preserved at:

- `docs/audits/phase0-audit-request.md`
- `docs/audits/phase0-audit-result.md`

Approved PRE-P1 decisions: `docs/audits/phase0-closeout.md`
Current competition facts: `docs/sources/competition-constraints.md`
The immutable original audited version remains recoverable at `phase0-input`
(`b83c3b5f44dfc1a2b755ae1fb2188945c5e0bbbd`).
`BOOTSTRAP-SHA256.json` fingerprints that historical input only.

The historical specification text follows unchanged.

---

Hi. I'm participating in ARC Prize 2026 — ARC-AGI-2 and I'm ready to begin the research/engineering phase.

Work with me as an engineering/research partner. Optimize for correctness, reproducibility, measurable generalization, runtime efficiency, scientific novelty, and clean engineering — not code volume, architectural fashion, or premature complexity.

WORKSPACE
Treat the currently opened repository root as `WORKSPACE_ROOT`.

Do not hard-code, persist, or recommend developer-specific absolute paths in tracked
project files. Use paths relative to `WORKSPACE_ROOT` unless an external runtime such as
Kaggle requires an absolute runtime mount path. Host-specific paths may appear in local,
ignored runtime evidence when genuinely useful, but public/source-controlled artifacts
should prefer logical resource IDs and relative paths.

LOCAL HARDWARE
This Windows development machine has Intel Iris Xe graphics and no NVIDIA CUDA device.
Windows/Cursor + private Git are the source of truth. Do not attempt to make a 14B AWQ checkpoint run on Intel merely for completeness.

A local `.venv/` may exist. It is intentional dependency isolation:
- do not recursively inspect/index it;
- do not commit it;
- do not copy/upload it as a Kaggle runtime;
- Kaggle's Linux/CUDA/package environment must be measured separately.

## PHASE 0 — READ-ONLY AUDIT

Do not create, move, rename, delete, or modify project files.
Git is expected to be initialized already at a clean pre-audit baseline. Do not mutate
Git state: do not stage, commit, amend, tag, push, pull, fetch, checkout/switch branches,
rewrite history, change remotes, or change Git configuration.
Do not install, upgrade, downgrade, or remove packages.
Do not mutate the Python/CUDA environment.
Read-only inspection, hashing, and read-only shell/Git commands are allowed.

Current material may include:
- Rules/ — official competition rules
- Overview/ — official competition material
- Data/arc-prize-2026-arc-agi-2-data/ — extracted official Kaggle competition data;
  expected to contain training/evaluation challenges+solutions, placeholder test challenges,
  and sample_submission.json
- Codes/ — public competitor/reference implementations
- Leaderboard/ — leaderboard/reference material
- Models/ — locally downloaded candidate checkpoints
- verify_hf_model_package.py — CPU-only model-package verifier
- hf_causal_lm_gpu_benchmark.py — NVIDIA-only HF causal-LM infrastructure benchmark
- ARC-AGI2-Execution-Strategy.md — proposed engineering/research strategy
- ARC-AGI2-Model-Selection-Protocol.md — proposed model-evaluation protocol
- .gitignore / .gitattributes / .editorconfig — repository hygiene policy
- BOOTSTRAP-SHA256.json — self-excluding bootstrap fingerprint manifest
- .venv/ — local environment; do not recursively inspect/index it

Inspect in this order:
1. Read-only Git state: current commit, branch, tag(s), remote(s), status, tracked files,
   ignore behavior, and canonical-file fingerprints
2. Rules/
3. Overview/
4. Data/arc-prize-2026-arc-agi-2-data/, including exact task/solution key alignment,
   task/test-output counts, grid validation, placeholder-test behavior, and exact
   sample_submission schema
5. Leaderboard/
6. Codes/
7. Models/ metadata/configuration only; never inspect binary weight shards as text
8. verify_hf_model_package.py
9. hf_causal_lm_gpu_benchmark.py
10. ARC-AGI2-Execution-Strategy.md
11. ARC-AGI2-Model-Selection-Protocol.md
12. .gitignore, .gitattributes, .editorconfig, and BOOTSTRAP-SHA256.json

The two strategy documents are hypotheses to audit, not authority. Challenge them where evidence supports something better.

## SOURCE DISCIPLINE

Classify important statements as:
CONFIRMED FACT
LOCAL-FILE OBSERVATION
INFERENCE
RECOMMENDATION
UNKNOWN / REQUIRES TESTING

Treat saved official Rules/Overview as authoritative for what those files state.
For time-sensitive constraints, verify current official Kaggle/ARC Prize sources when web access is available.

Do not trust filenames, notebook comments, leaderboard claims, strategy documents, or my assumptions without verification.

If current official information conflicts with saved official material, report the conflict with source/date/version where possible. Do not silently reconcile it.

For important competition constraints, cite the exact local file/path or official URL.
If something cannot be verified, mark it UNKNOWN / REQUIRES TESTING.

## THIRD-PARTY / REFERENCE CODE

Treat Codes/ as read-only research material, never as our source tree.

During Phase 0, do not execute third-party notebooks, scripts, installers, setup commands, or shell commands unless I explicitly approve execution.

Do not copy task-specific solutions, outputs, memorized mappings, or benchmark-specific logic into our solver.

For each meaningful reference implementation identify:
- solver family / architecture
- documented score, if verifiable
- model/checkpoint
- training/test-time adaptation
- candidate generation and selection
- augmentation
- compute/runtime assumptions
- dependencies
- license/provenance
- strongest reusable ideas
- weaknesses/failure assumptions
- what is suitable for baseline reproduction
- what must not be copied/redistributed without verification

Track provenance for every external idea/model/dataset/code dependency that materially influences our work.

Also identify any public task IDs or outputs explicitly embedded in third-party code so we can maintain a contamination/exposure ledger for later experiments.

## COMPETITION CONSTRAINTS — VERIFY FIRST

Verify current official requirements including:
- Code Competition execution/submission mechanics
- offline final inference
- notebook/runtime limits
- accelerator availability, including ARC-specific L4x4 if currently offered
- submission.json schema
- exact scoring unit
- required number of attempts per test output
- public/private evaluation behavior
- submission limits
- external model/data/tool/dependency rules
- open-source/reproducibility obligations
- license requirements
- requirements relevant to the Solution Writeup/Paper Track

Hosted GPT/Claude/Grok/Gemini/OpenAI/Anthropic or similar APIs may assist development but must never become dependencies of the submitted Kaggle solver.

## EXECUTION ROLES TO AUDIT

LOCAL WINDOWS / CURSOR — SOURCE OF TRUTH
- repository/Git
- ARC I/O/schema validation
- representations/object extraction
- deterministic transforms / DSL / validated IR/AST
- search/verifier
- structured failure feedback
- ranking/diversification
- evaluation/splits
- submission formatting
- tests/experiment records/docs
- CPU-compatible experiments

NVIDIA DEVELOPMENT — OPTIONAL
- repeated local-model experiments
- prompt/program-generation experiments
- adaptation/fine-tuning only if later justified
- batching/throughput experiments

KAGGLE ARC L4 — AUTHORITATIVE
- model/quantization/runtime compatibility
- exact package compatibility
- load time/VRAM/throughput
- single-GPU fit
- batching/multi-GPU strategy
- fully offline end-to-end runtime
- competition rerun/submission behavior

Kaggle is authoritative for final compatibility/runtime decisions. External NVIDIA is only an iteration accelerator and must not create provider-specific solver dependencies.

Investigate a clean local-repository -> Kaggle run/results -> local-repository workflow using supported Kaggle tooling while keeping local Git as source of truth.

## MODEL-AGNOSTIC SOLVER CONTRACT

Current downloaded candidate:
Qwen2.5-Coder-14B-Instruct-AWQ

Treat it as Candidate A, not as a permanent dependency or presumed winner.

The competition-independent solver must not import or depend directly on Qwen, Transformers, AWQ, or a specific checkpoint.

Design toward two stable boundaries:

1. HypothesisGenerator
   task/context/budget -> normalized candidate hypotheses/programs

2. ModelAdapter
   model profile + prompt/context -> model-specific generation/parsing -> normalized candidates

Local tests must be able to use:
- deterministic/no-model generators;
- recorded GPU-output fixtures;
- mock/failure backends.

NVIDIA environments may plug in Qwen or another eligible local model without changing ARC core logic.

Do not fake Qwen behavior locally.

Do not attempt a magical universal loader. Start with a controlled compatibility envelope: offline/local text causal LMs usable as hypothesis/program generators. Add another adapter only if a materially different model family earns evaluation.

Each model profile should record:
- immutable profile ID
- checkpoint/source/revision or artifact fingerprint
- license/provenance
- architecture/model family
- loader/adapter family
- tokenizer/chat-template behavior
- quantization/dtype
- trust_remote_code requirement
- context limits
- generation/stop settings
- required packages
- resource location
- measured VRAM/throughput
- experiment IDs using that exact profile

## MODEL SELECTION — SCIENTIFIC, NOT MODEL SHOPPING

Before permanently selecting a model, define a small fixed tournament using frozen labeled ARC development tasks plus an untouched local holdout.

Stage A — infrastructure/legal screen:
- competition/license compatibility
- complete offline packaging
- reproducible target-environment loading
- intended GPU fit without pathological offload
- acceptable throughput/runtime

Stage B — ARC capability under matched or explicitly normalized budgets:
- structured-output parse rate
- executable-candidate rate
- exact demo-consistency on demonstrations, explicitly not treated as proof of generalization
- distinct valid hypotheses at fixed K
- candidate-oracle success at fixed K
- end-to-end held-out exact-match contribution
- GPU-seconds per solved output
- representation/augmentation consistency
- failure taxonomy

Prefer reproducible held-out gains and a useful accuracy/runtime Pareto frontier, not parameter count or one lucky development-set result.

Keep the shortlist intentionally small and evidence-driven. Record rejected candidates and why. Do not repeatedly query the Kaggle public leaderboard to choose models.

Possible outcomes include:
- one default model
- deterministic solver first, model fallback second
- small fast model + stronger hard-task model
- specialist routing
- a two-model ensemble only if held-out gain justifies runtime
- abandoning a model family

Any router/ensemble must itself be ablated.

## RESEARCH HYPOTHESIS TO CHALLENGE

Current direction:

ARC task
-> raw-grid + structural/object representation
-> deterministic transformations / constrained DSL search / model hypotheses
-> normalized candidate IR
-> restricted candidate execution
-> exact verification against all demonstrations
-> structured counterexample/error analysis
-> targeted repair/refinement
-> candidate ranking + diversity
-> final two predictions

This is a hypothesis, not doctrine. Challenge or replace components when controlled evidence supports something better.

The model should primarily propose explicit, verifiable hypotheses/transformations/programs rather than blindly guess final grids.

Prefer constrained typed transformations, a validated IR/AST, or similarly restricted execution. Do not execute unrestricted model-generated Python.

## ENGINEERING PRINCIPLES

Eventually use:
- pathlib/project-relative paths
- thin Kaggle integration
- competition-independent core with no GPU/model package dependency unless technically necessary
- separate model adapters and model profiles
- explicit seeds where meaningful
- small typed testable modules
- unit tests for I/O, representations, transforms, verification, ranking, submission
- recorded model-output fixtures so downstream logic can be reproduced locally
- structured experiment IDs and machine-readable run manifests
- a result-provenance contract linking important results to experiment ID, Git commit,
  model profile(s), configuration, dataset/split version, runtime environment,
  compute budget, metrics, and immutable result artifacts
- code commit + config/profile IDs associated with important results
- graceful fallbacks
- strict candidate-execution limits
- global runtime deadline with safety margin
- adaptive per-task compute
- batching/multi-GPU only after measurement
- diagnostics sufficient to explain success/failure
- candidate lineage sufficient to trace selected predictions back through source,
  verification, counterexample, and repair steps
- explicit pair-aware selection/ablation for attempt_1 + attempt_2 if the verified
  competition metric makes marginal coverage relevant
- recorded model-output fixtures for deterministic replay

Do not add abstractions for hypothetical future needs.
Never optimize solely against the Kaggle public leaderboard.

## EVALUATION

Before optimization establish:
- development folds
- a versioned selection/checkpoint set used only at planned decision points
- a separately sealed checkpoint set for preregistered confirmation batches
- task/provenance exposure ledger for public reference code
- sparse Kaggle public-leaderboard feedback
- official exact-match score per test output as primary competition metric
- optional whole-task success
- pixel accuracy only as a diagnostic
- runtime/task
- CPU/GPU memory
- model generation throughput
- solver coverage/failure categories
- useful candidate-generation/verification statistics
- pair-selection quality for attempt_1/attempt_2 where applicable
- candidate-lineage diagnostics for selected predictions

Every important change:
hypothesis -> baseline -> intervention -> experiment -> metric -> result -> conclusion

Prefer the smallest falsifiable experiment. Run ablations for components later claimed to matter. Keep exploratory, holdout, Kaggle-public, and final/private evidence separate.

## REPOSITORY / GIT

The repository is expected to already exist locally and have a PRIVATE GitHub remote
before this authoritative audit. Phase 0 must not mutate it.

Audit:
- clean working-tree status;
- current branch/commit/tag;
- remote URL without exposing credentials;
- whether the intended `phase0-input` baseline contains only allowlisted tracked files;
- `.gitignore`, `.gitattributes`, and `.editorconfig`;
- author email/privacy risk in commit metadata;
- accidental tracking of Data/, Models/, Codes/, .venv/, caches, secrets, generated
  submissions, or local reference snapshots.

After this audit propose only the smallest justified structure separating:
- our ARC core
- model interfaces/adapters/profiles
- tests
- benchmarks
- experiments/evidence
- Kaggle integration
- official references
- third-party references
- Data/
- Models/

Do not commit Data/, Models/, .venv/, checkpoints, caches, secrets, generated submissions, large generated artifacts, or third-party code whose redistribution license is unverified.

Plan to maintain:
- README.md
- EXPERIMENTS.md
- THIRD_PARTY.md
- architecture/methodology documentation
- data/provenance exposure notes
- dependency/environment specifications
- lightweight audit/decision records for major architecture choices where useful
- selective AI-assistance provenance for major prompts/results that materially affect
  scientific or competition claims; do not preserve routine chat noise

Propose a document/change-control policy in which active canonical filenames remain
stable and Git commits/tags provide the authoritative version history. Do not recommend
`v1`, `v2`, `FINAL2`, or date-suffixed duplicate files in the active tree merely for
history.

Keep main runnable. Use meaningful milestone commits and experimental branches. Do not manufacture development history or hide AI assistance. The work must be understandable, reproducible, and technically defensible by me.

## PAPER / SOLUTION-WRITEUP READINESS

Do not write the paper now.

From the first meaningful experiment preserve:
research question, hypothesis, rationale, version/commit, config, model profile, split, score, runtime, compute, successful/failed experiments, failure analysis, ablations, conclusions, and provenance.

Model-selection methodology can support completeness/theory/universality, but is not automatically novelty. Novelty claims require evidence.

## MODEL PACKAGE / GPU BENCHMARK

Audit `verify_hf_model_package.py` statically. It should remain CPU-only, generic across
ordinary Hugging Face/safetensors packages where practical, and avoid loading model tensors.

Specifically verify that it cannot report PASS when explicit expected model type,
architecture, or quantization constraints fail; that indexed shard paths are safe and
complete; that real tokenizer artifacts are present; that safetensors headers/shards are
structurally plausible; that remote-code metadata is explicit; that fingerprints clearly
state whether they are metadata-only or full-content; and that source-controlled output
does not unnecessarily leak developer-specific absolute paths.

Audit `hf_causal_lm_gpu_benchmark.py` statically. Do not execute a large model during Phase 0.

Specifically verify that explicit profile expectations, single-GPU/no-offload requirements,
and deterministic-repeat requirements can fail the benchmark rather than merely warn;
that machine-readable output distinguishes success/failure; that per-run timing/output
hashes and meaningful GPU/process telemetry are retained; and that throughput labels do
not claim isolated decode speed when the timer includes prefill.

The GPU benchmark is for the controlled HF causal-LM compatibility envelope, not every possible model family.

Check:
- strict offline behavior
- package completeness
- quantization metadata
- runtime/package telemetry
- PyTorch/Transformers/CUDA assumptions
- explicit deterministic model-path selection
- device placement
- single-GPU fit test
- load-time correctness
- per-GPU/peak VRAM
- prompt/output token accounting
- warm latency/throughput methodology
- empirical deterministic greedy reruns
- CPU/disk offload detection
- artifact/config fingerprints
- clean interruption
- machine-readable result export
- portability between external NVIDIA and Kaggle
- benchmark-source fingerprint and fixed test-prompt fingerprints in machine-readable
  output so infrastructure results can be tied to the exact benchmark procedure

Dependency changes must be driven by observed compatibility failures, not by package-name assumptions.

Determine:
1. the smallest first Kaggle L4 infrastructure benchmark;
2. what must remain identical across external-NVIDIA/Kaggle measurements;
3. which experiments belong on Kaggle;
4. when external NVIDIA materially improves iteration speed;
5. how to push/run/retrieve Kaggle experiments cleanly;
6. when a generic benchmark is sufficient versus when a model-family-specific benchmark/adapter is required.

## PHASE 0 RESPONSE

Return a concise but technically complete audit:

1. Verified competition constraints
2. Workspace/resource inventory
3. Reference-solution comparison
4. Local environment + downloaded-model assessment
5. Errors, risks, questionable assumptions, missing components
6. Recommended solver architecture and normalized candidate contract
7. Recommended repository tree
8. Evaluation/experiment protocol + contamination safeguards
9. Local <-> NVIDIA <-> Kaggle execution/deployment plan
10. Model compatibility/selection plan
11. Git baseline-hygiene audit + post-audit change/commit plan
12. Three falsifiable first research experiments, each with hypothesis, baseline, intervention, metric, and failure criterion
13. Exact first Kaggle GPU infrastructure benchmark
14. What remains CPU/local vs GPU-dependent
15. Exact smallest Phase 1 milestone
16. Proposed result-provenance manifest: required fields, immutable run-artifact layout,
    and how results will link back to Git/config/model/split/environment evidence
17. Candidate-lineage design sufficient to trace final predictions through proposal,
    verification, counterexample, repair, ranking, and source profile
18. attempt_1/attempt_2 pair-selection strategy and the smallest ablation needed to
    establish whether marginal-coverage selection beats naive top-2 ranking
19. Document/Git change-control policy, including selective preservation of material
    AI-assisted prompts/results without creating a chat-log archive
20. Minimal Phase-1 CPU CI plan and final clean-room reproducibility checklist
21. Exact validation of the extracted six-file official data package, with file hashes,
    key/count/schema observations, and anything that differs from saved documentation
22. Pre-audit Git-baseline verdict: whether the committed `phase0-input` state is clean,
    portable, private-safe, and suitable to become the root of the permanent history
23. Explicit list of findings from this audit that require code/doc changes before the
    first Phase-1 implementation commit, separated from optional improvements

Use plain technical language. No marketing, filler, exaggerated confidence, or unsupported claims.

Do not create/modify files.
Do not mutate Git state.
Do not build the solver.
Do not mutate the environment.
Do not claim anything is optimal, novel, state-of-the-art, or likely to win without evidence.

STOP after Phase 0 and wait for my approval.
