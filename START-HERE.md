# START HERE — ARC Prize 2026 / ARC-AGI-2

This repository is the clean development root for the ARC Prize 2026 ARC-AGI-2 track.

## Path policy

Treat the currently opened repository root as `WORKSPACE_ROOT`.
Tracked project files must not depend on a developer-specific absolute Windows path.
Use project-relative paths wherever possible.

A clean local layout is intentionally allowed to differ from the GitHub slug. Recommended:

    C:\dev\arc-prize-2026\arc-agi-2

Remote repository:

    arc-prize-2026-arc-agi-2

## Canonical pre-Phase-0 files

- `ARC-AGI2-Phase0-Audit.md`
- `ARC-AGI2-Execution-Strategy.md`
- `ARC-AGI2-Model-Selection-Protocol.md`
- `verify_hf_model_package.py`
- `hf_causal_lm_gpu_benchmark.py`

`START-HERE.md` is the bootstrap guide. Keep canonical filenames stable; Git history/tags
are the version history.

## Expected local-only resources

These may exist locally but must remain outside Git initially:

- `Data/arc-prize-2026-arc-agi-2-data/`
- `Models/`
- `Codes/`
- `Rules/`
- `Overview/`
- `Leaderboard/`
- `.venv/`

The official data directory is expected to contain:

- `arc-agi_training_challenges.json`
- `arc-agi_training_solutions.json`
- `arc-agi_evaluation_challenges.json`
- `arc-agi_evaluation_solutions.json`
- `arc-agi_test_challenges.json`
- `sample_submission.json`

## Git state before the authoritative Phase-0 audit

For the clean restart, Git should already be initialized on `main`, connected to the
private GitHub repository, and committed at a clean pre-audit baseline containing only:

- the five canonical audit/strategy/script files above;
- this `START-HERE.md`;
- `.gitignore`;
- `.gitattributes`;
- `.editorconfig`;
- `BOOTSTRAP-SHA256.json` (self-excluding fingerprint manifest for the other bootstrap files).

Do not commit local competition data, model weights, reference notebooks, local official
snapshots, `.venv`, generated submissions, caches, secrets, or large artifacts.

A tag such as `phase0-input` may mark this exact audit input.

Before the first commit, verify Git author name/email intentionally. If the repository may
become public, use the GitHub-provided no-reply email if you do not want a personal email
embedded permanently in commit metadata.

## Cursor Phase-0 bootstrap prompt

With Cursor Privacy Mode enabled, open this repository root and send:

> Read `START-HERE.md` and `ARC-AGI2-Phase0-Audit.md` completely before doing anything.
> Treat `ARC-AGI2-Phase0-Audit.md` as the governing instruction for this turn. Execute
> **Phase 0 only** from the current clean committed repository state. Inspect the other
> canonical files and local workspace resources it names. Use read-only inspection only:
> do not create, modify, move, rename, or delete files; do not mutate Git state; do not
> install or change packages; do not mutate the environment; and do not execute
> third-party code. Return the complete Phase-0 audit requested by the audit file in chat,
> then stop and wait for my approval.

Do not paste the full audit specification into chat as a second copy.

## Environment policy

Create the local `.venv` fresh at the new workspace path with Python 3.12.
Do not move/reuse an old virtual environment across workspace paths.

Do not install CUDA, AutoAWQ, bitsandbytes, vLLM, flash-attn, or other GPU packages on
the Intel Iris Xe development machine merely for completeness.

## Model package check

The CPU verifier is an integrity/provenance utility. It does not establish inference
compatibility, legal eligibility, or ARC quality.

Example:

```powershell
python verify_hf_model_package.py `
  --model-dir "Models/qwen2.5_14b_4bit" `
  --expect-model-type qwen2 `
  --expect-architecture Qwen2ForCausalLM `
  --expect-quantization awq `
  --source-revision eb3172f06a6d6b3a15f08947b0668d782e4d2d2c
```

Use `--hash-weights` when creating a full-content archival fingerprint.

## Change control

Phase 0 is read-only. If Cursor wants a file changed, it must recommend the change in the
audit rather than editing the file.

After the authoritative audit is reviewed:

1. preserve the audit verbatim in `docs/audits/`;
2. commit that audit separately;
3. apply approved audit-driven corrections in subsequent commits;
4. only then begin Phase 1.

Important solver/model prompts are versioned as experiment/configuration artifacts.
Material AI-assisted audits/architecture decisions may be preserved selectively. Routine
debug chat is not a research artifact.
