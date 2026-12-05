# AI onboarding

Portfolio and review readers should start at `README.md` and `docs/results.md`. This file is an internal handoff for a newly connected coding session. It is not a results summary, and it does not change the score record.

Read it, report your understanding, and propose one next action before changing files or executing an experiment.

`START-HERE.md` remains the engineering guide for the workspace. This file tells you which records to trust and what is currently unresolved.

## Mission

Build a reproducible, measurable solver for static ARC-AGI-2 grid tasks. Prefer exact verification, controlled experiments, and evidence of generalization. Git in the main repository is the source of truth for maintained source and current project state. A chat message, a handoff note, or a summary is weaker than the commit and the retained artifact it cites.

Environment qualification of a model is not a solver score and is not a competition result.

## Roles

- **Main repository**, `mlhzer/arc-prize-2026-arc-agi-2`: maintained source, contracts, evaluation policy, competition constraints, and the current state ledger.
- **Evidence repository**, `mlhzer/arc-prize-2026-arc-agi-2-evidence`: private historical and derived records. An archived file does not prove that an experiment passed, and it does not replace the main state ledger. Read its `README.md` before adding anything there.
- **Git history**: commits and tags are the version history. Compare local `HEAD` with `origin/main` before assuming they match. Commit `9b2c5f9a139440e716dc12b44ee9f498d240a427` still contains the earlier prompt attribution. The later handoff commit and this reconciliation are the current reading. Recheck `HEAD` before publishing.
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
9. Evidence repository: `README.md`, `candidate-a-kaggle-dataset-identity.md`, `candidate-a-qualification-evidence-summary.md`, and `notebooks/README.md` with the archived solver notebook.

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

`docs/research/provenance/phase3-candidate-a-compatibility-patch.md` still uses operational-verification language from before the notebook archive. Cell 41 of the archived notebook prints the patched hash. The patched bytes are not in the archive, and the note does not identify a Kaggle saved version.

`docs/research/provenance/phase3-candidate-a-awq-gptqmodel-dependency.md` is the historical checkpoint that ends at installation pending. It is not a record of a verified successful run.

`README.md` records that Phase 1 is implemented. `ARC-AGI2-Execution-Strategy.md` still describes Phase 1 as the milestone whose directories are created when implementation starts. That strategy sentence is older than the code. The tags `phase1-baseline` and `phase2-transform-search`, and `evidence/runs/`, are the run history.

## Evidence, summaries, and claims

Retained execution evidence is saved notebook output, command output, platform metadata, or a file whose bytes and hash you can recompute.

A provenance note restates records. It is not a new run. On the prompt, follow `docs/research/provenance/phase3-candidate-a-qualification.md`: cell 46 used `Solve this ARC task:`, and the canonical diagnostic still says `Reply with the single word pong.`

A `print` statement in source is not captured stdout. A narrative size or prompt is not a recovered output file.

When records disagree, keep the disagreement visible. Do not reconcile it by assumption.

## Candidate A

Candidate A is Qwen2.5-Coder-14B-Instruct-AWQ. Identity, frozen manifest, profile, diagnostic, and installer hashes are in `docs/research/ARC_PROJECT_STATE.md`.

The retained notebook `research/kaggle/candidate-a-qualification/candidate-a-qualification-pre-gptqmodel.ipynb`, SHA-256 `392db642012c9ba8225365e328c8f4f0adce19d6a77b4556c0616e8b990c7d65`, is a historical failure. Its saved output says `Classification: FAIL` and `Diagnostic exited with code: 1`. It reports output sizes 15,898, 859, and 10,415 bytes for the JSON, Markdown, and observation files.

The downloaded notebook is archived in the evidence repository at `notebooks/arc-prize-2026-arc-agi-2-solver.ipynb`, SHA-256 `8f4af87682f943df572d98a2d6f82e497f23bb52ff320074668db4f44d97b57b`, commit `426ec5ed123d5e7b6e6a33bbc43dd309f0faaf2d`.

Cell 46, execution count 16, records `MODEL LOAD: PASS` and `GENERATION: PASS` for `prompt = "Solve this ARC task:"`, with `max_new_tokens=8`, `do_sample=False`, `num_beams=1`, and `use_cache=True`. The recorded times are 184.15 and 2.62 seconds.

Cell 47, execution count 17, records `PASS_WITH_KNOWN_METADATA_DISCREPANCY` and exit code 0 after running the 40,191-byte diagnostic path. It reports sizes 16,263, 952, and 10,415 bytes. Cell 21 recorded the canonical diagnostic SHA-256 about 58 minutes earlier. Cell 47 checked size only.

The canonical diagnostic still defines `TINY_USER_PROMPT = "Reply with the single word pong."` The shared 10,415-byte observation size does not identify the failure notebook and cell 47 as one run.

Known gaps:

- No Kaggle saved-version ID or session ID is in the archived notebook.
- The three cell 47 output files and their hashes are not archived.
- The patched `hub.py` hash is printed by cell 41, and the patched bytes are not preserved.
- The notebook metadata says GPU off, while cell 46 records four L4 GPUs.
- Stage A has not been successfully executed.

## Phase 1 and Candidate A

Phase 1 is a model-free baseline and is implemented. Phase 2 v1 and the bounded-translation v2 development run are recorded in `evidence/runs/`. Candidate A is later model-infrastructure and environment-qualification work. It is not the solver baseline.

The strategy document does not decide how those lines relate. Candidate A is not declared a replacement for Phase 1. The open decision, and the evidence needed to close it, is in `docs/research/ARC_PROJECT_STATE.md` under "Open strategy decision".

## Dataset identity

Use the evidence dataset-identity note as the point-in-time owned listing. It confirmed these three IDs, each `ready` at version 1:

- `mlhzer/arc-agi-2-candidate-a-stage-a-execution-bundle`
- `mlhzer/arc-agi-2-candidate-a-runtime-scripts`
- `mlhzer/arc-candidate-a-offline-dependencies`

`mlhzer/arc-candidate-a-runtime-scripts` is a local metadata ID. It is not the published runtime-script ID. Other local and historical IDs are listed in the state ledger. An absent owned-listing entry or HTTP 403 does not establish deletion, renaming, or nonexistence.

Any future dataset publication needs its own review of the intended slug, dataset metadata, publication result, and version.

## Current priority

The bounded-translation development result is baseline 2/755, Phase 2 v1 9/755, and translation v2 12/755. Colour-specific v3 scored 11/755 with 111 tasks at the node cap. Singleton-restricted v4 scored 9/755. Repeated local-rule v5 scored 5/755. Compositional grid programs v6 scored 14/755 and met its development criterion of strictly more than 12/755. All of these are development-only. The consumed sealed-confirmation set stays closed. v6 is the best recorded model-free development arm, and that score is not a generalization claim. Candidate A now loads on qualification kernel version 3. That is an environment result on branch `candidate-a-stage-a-qualification`, not an ARC score.

The state ledger's next action is not another larger search budget. Do not start Stage A or treat Candidate A generation as the next solver experiment.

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
