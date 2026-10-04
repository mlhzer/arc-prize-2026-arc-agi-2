# AI onboarding

This is the entry point for a newly connected AI. Read it, report your understanding, and propose one next action before changing files or executing an experiment.

`START-HERE.md` remains the engineering guide for the workspace. This file tells you which records to trust and what is currently unresolved.

## Mission

Build a reproducible, measurable solver for static ARC-AGI-2 grid tasks. Prefer exact verification, controlled experiments, and evidence of generalization. Git in the main repository is the source of truth for maintained source and current project state. A chat message, a handoff note, or a summary is weaker than the commit and the retained artifact it cites.

Environment qualification of a model is not a solver score and is not a competition result.

## Roles

- **Main repository**, `mlhzer/arc-prize-2026-arc-agi-2`: maintained source, contracts, evaluation policy, competition constraints, and the current state ledger.
- **Evidence repository**, `mlhzer/arc-prize-2026-arc-agi-2-evidence`: private historical and derived records. An archived file does not prove that an experiment passed, and it does not replace the main state ledger. Read its `README.md` before adding anything there.
- **Git history**: commits and tags are the version history. Compare local `HEAD` with `origin/main` before assuming GitHub has the working tree. A prior audit reported local `main` four commits ahead of GitHub `main` at `827dd11c012e744f3a4756768a1ec12c2b538ae4`, with local commit `9b2c5f9a139440e716dc12b44ee9f498d240a427`. Recheck that before any publication. That commit still contains the earlier prompt attribution and the earlier next step, dataset canonicalization. The working-tree corrections to the prompt attribution, the output-size comparison, and the Kaggle-history priority are not in that commit until a later documentation commit is created.
- **Cursor**: local editing and review. It does not create scientific evidence by itself.
- **Kaggle**: execution environment. A listing, notebook, or dataset is evidence of a run only when retained output or platform metadata says so.

## Reading order

1. This file.
2. `START-HERE.md`.
3. `docs/research/ARC_PROJECT_STATE.md`.
4. `docs/evaluation-policy.md`.
5. `docs/sources/competition-constraints.md`.
6. `docs/contracts/phase1-contracts.md`.
7. `ARC-AGI2-Execution-Strategy.md`, as a roadmap and hypothesis.
8. The Candidate A notes named in the state ledger.
9. Evidence repository: `README.md`, `candidate-a-kaggle-dataset-identity.md`, and `candidate-a-qualification-evidence-summary.md`.

## Which document decides what

| Question | Authority |
| --- | --- |
| Current gate and Candidate A status | `docs/research/ARC_PROJECT_STATE.md` |
| Evidence classes and metrics | `docs/evaluation-policy.md` |
| Live competition constraints | `docs/sources/competition-constraints.md` |
| Phase 1 model-free contract | `docs/contracts/phase1-contracts.md` |
| Roadmap and hypothesis | `ARC-AGI2-Execution-Strategy.md` |
| Owned dataset listing at one past query | Evidence `candidate-a-kaggle-dataset-identity.md` |
| Qualification provenance | Working-tree `docs/research/provenance/phase3-candidate-a-qualification.md` |

Evidence `candidate-a-qualification-evidence-summary.md`, at commit `d9ce49485502e7cc55154ce2d894b2ec87d5a584`, archives what the earlier reviewed records reported. The working-tree qualification note supersedes that summary on the prompt attribution and states the provenance limit. The summary is not independently recovered execution evidence.

`docs/research/ARC_MASTER_AI_HANDOFF.md` is an untracked historical handoff, not the current state ledger. It conflicts with this handoff on the qualification PASS, the prompt `Solve this ARC task:`, and a next gate of dataset canonicalization. Do not use those claims as current authority. Leave that file unchanged and uncommitted unless a separate review authorizes a change.

`docs/research/provenance/phase3-candidate-a-compatibility-patch.md` uses operational-verification language for narrative outcomes from the unrecovered later report. It does not recover the exact patched bytes or identify the successful execution.

`docs/research/provenance/phase3-candidate-a-awq-gptqmodel-dependency.md` is the historical checkpoint that ends at installation pending. It is not a record of a verified successful run.

`README.md` still says Phase 1 is not yet implemented. `ARC-AGI2-Execution-Strategy.md` still describes Phase 1 as the model-free milestone whose directories are created when implementation starts. Leave both unchanged. A later, explicitly authorized consistency decision can review them. The tags `phase1-baseline` and `phase2-transform-search`, and `evidence/runs/`, record later baseline work. Use the tags and run records for that history.

## Evidence, summaries, and claims

Retained execution evidence is saved notebook output, command output, platform metadata, or a file whose bytes and hash you can recompute.

A provenance note restates records. It is not a new run. Where the evidence summary and the working-tree qualification note differ on the prompt, follow the working-tree note.

A `print` statement in source is not captured stdout. A narrative size or prompt is not a recovered output file.

When records disagree, keep the disagreement visible. Do not reconcile it by assumption.

## Candidate A

Candidate A is Qwen2.5-Coder-14B-Instruct-AWQ. Identity, frozen manifest, profile, diagnostic, and installer hashes are in `docs/research/ARC_PROJECT_STATE.md`.

The retained notebook `research/kaggle/candidate-a-qualification/candidate-a-qualification-pre-gptqmodel.ipynb`, SHA-256 `392db642012c9ba8225365e328c8f4f0adce19d6a77b4556c0616e8b990c7d65`, is a historical failure. Its saved output says `Classification: FAIL` and `Diagnostic exited with code: 1`. It reports output sizes 15,898, 859, and 10,415 bytes for the JSON, Markdown, and observation files.

`PASS_WITH_KNOWN_METADATA_DISCREPANCY`, exit code 0, is a reported later result. Its notebook version, session, and output bytes have not been recovered. The later narrative reports sizes 16,263, 952, and 10,415 bytes. The shared 10,415-byte observation size does not show that the two runs are the same run.

The canonical diagnostic defines `TINY_USER_PROMPT = "Reply with the single word pong."` and `MAX_NEW_TOKENS = 8`. The narrative sentence beginning `Solve this ARC task:` is not attributed to that diagnostic. The exact prompt of the reported pass remains unverified.

Known provenance gaps:

- No recovered notebook version or session for the reported pass.
- No retained bytes for the later output files.
- The patched `gptqmodel/utils/hub.py` hash `dac77da9a199f5b09ed35f400c50dc0ff03fd2259e4df9b43b00e086a85406eb` is historically recorded and not independently reconstructable.
- Stage A has not been successfully executed.

## Phase 1 and Candidate A

Phase 1 is a model-free baseline. Phase 2 transform-search evidence also exists. Candidate A is later model-infrastructure and environment-qualification work.

The strategy document does not decide how those lines relate. Candidate A is not declared a replacement for Phase 1. The open decision, and the evidence needed to close it, is in `docs/research/ARC_PROJECT_STATE.md` under "Open strategy decision".

## Dataset identity

Use the evidence dataset-identity note as the point-in-time owned listing. It confirmed these three IDs, each `ready` at version 1:

- `mlhzer/arc-agi-2-candidate-a-stage-a-execution-bundle`
- `mlhzer/arc-agi-2-candidate-a-runtime-scripts`
- `mlhzer/arc-candidate-a-offline-dependencies`

`mlhzer/arc-candidate-a-runtime-scripts` is a local metadata ID. It is not the published runtime-script ID. Other local and historical IDs are listed in the state ledger. An absent owned-listing entry or HTTP 403 does not establish deletion, renaming, or nonexistence.

Any future dataset publication needs its own review of the intended slug, dataset metadata, publication result, and version.

## Current priority

The local-record search is complete. The next technical investigation is a metadata-only inspection of existing Kaggle notebook and version history, to see what can be established about the reported historical PASS.

- A kernel's latest-run timestamp does not identify the notebook source version that ran.
- A metadata-only inspection is not sufficient if a required provenance link remains unresolved.
- This initial inspection must not execute or rerun a notebook, publish or update datasets, or mutate Kaggle resources.
- Do not retrieve or pull source snapshots, execution logs, or outputs in this initial metadata-only step. If metadata leaves a required provenance link unresolved, report the precise gap and request approval for a separately scoped read-only retrieval.

Do not treat the reported pass as a solver score or a competition result.

## Do not stage during cleanup

Do not stage or commit these merely as part of a broad cleanup. They need separate classification or authorization:

- `_records/`
- `research/`
- `docs/research/provenance/candidate-a-kaggle-dataset-identity.md`, the untracked duplicate in this repository
- `docs/research/ARC_MASTER_AI_HANDOFF.md`

Preserve the historical failure notebook and the other untracked work. Do not delete them.

## Before you change anything

Report:

- which commit you are on, and whether it matches `origin/main`
- which documents you treated as authoritative
- what Candidate A status you believe is retained versus only reported
- one proposed next action

Wait for approval before editing files, running experiments, or calling Kaggle.
