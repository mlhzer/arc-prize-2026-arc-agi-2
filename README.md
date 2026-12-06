> **Historical research branch — not the current portfolio version.** This branch preserves an earlier experimental qualification snapshot. For the current project overview, cleaned public release, latest documented Kaggle submissions, score provenance, and current status, use the [main branch](https://github.com/mlhzer/arc-prize-2026-arc-agi-2/tree/main). The qualification notes below are historical and must not be treated as the current status of main.

# ARC Prize 2026 — ARC-AGI-2

Independent research and engineering for the ARC Prize 2026 ARC-AGI-2 track.

This is not an official ARC Prize or Kaggle repository and is not affiliated
with ARC Prize Foundation, Kaggle, or the competition organizers.

## Objective

Build a reproducible, measurable, model-agnostic solver for static ARC-AGI-2
grid tasks. Optimize for correctness, exact verification, controlled
experimentation, and evidence of generalization — not code volume or
unsupported performance claims.

## Current status

Phase 0 is complete. The authoritative audit is preserved and the approved
PRE-P1 closeout corrections are applied.

Phase 1, the model-free baseline, is implemented. Tag `phase1-baseline` records that development run. Phase 2 exact-fit search and the later bounded-translation development run are recorded separately. They are not a leaderboard score.

There is no project leaderboard score, novelty claim, or competition result
to report.

## Methodology

- Keep local Git as the source of truth.
- Separate development, decision, sealed-confirmation, public-evaluation,
  Kaggle-public, and final-private evidence.
- Treat demo-consistency as a diagnostic, not as generalization.
- Record claim-bearing results with compact reproducible evidence.
- Do not optimize solely against the Kaggle public leaderboard.

## Repository map

- `START-HERE.md` — navigation for the current workspace.
- `docs/audits/` — immutable Phase-0 evidence and the closeout record.
- `docs/sources/competition-constraints.md` — live competition facts.
- `docs/sources/data-source-manifest.json` — official local data identity.
- `docs/exposure-ledger.md` — contamination / exposure history.
- `docs/evaluation-policy.md` — evidence taxonomy and metric policy.
- `docs/contracts/phase1-contracts.md` — approved Phase-1 contracts.
- `ARC-AGI2-Execution-Strategy.md` — research/engineering roadmap.
- `ARC-AGI2-Model-Selection-Protocol.md` — later-phase model protocol.
- `verify_hf_model_package.py` — pre-hardening CPU package checks.
- `hf_causal_lm_gpu_benchmark.py` — pre-hardening GPU measurement code.

## Data, models, and references

Official competition data, model weights, quarantined reference notebooks,
and local official snapshots stay outside Git. See `THIRD_PARTY.md`.

## Reproducibility

`BOOTSTRAP-SHA256.json` is historical fingerprint evidence for the immutable
`phase0-input` baseline. It is not regenerated for later repository states.

Future claim-bearing runs belong under `evidence/runs/` as compact tracked
records. Raw or heavy outputs belong under ignored `local-artifacts/`.

## License

Original project-authored software and methods are MIT-0. Third-party data,
models, and reference material are not relicensed by this repository.
