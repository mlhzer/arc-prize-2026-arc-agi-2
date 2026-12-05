# Results

This page is the public score record. It separates development measurements, one official model-free submission, later neural public-leaderboard notes, and environment qualification. A private or final competition score is not in this repository yet.

The metric for the model-free runs is exact pass@2: a test output counts as correct when either attempt matches the solution grid. Ratios below are correct outputs over outputs in that split, unless a row says otherwise.

## Model-free solver

These figures come from `evidence/runs/`. They use official training tasks. Several of those tasks were already exposed to earlier inspection. A higher development number is not a leaderboard score and does not reopen the sealed split.

| Run | Score | Evidence | Reading |
| --- | --- | --- | --- |
| Phase 1 identity and rotate-180 | 0/44 | `evidence/runs/phase1-baseline-identity-rotate180-v1` | First baseline. Tag `phase1-baseline`. |
| Phase 2 decision split | 2/164 against a baseline of 0/164 | `evidence/runs/phase2-decision-v1` | Exact-fit search beat the baseline on the decision split. |
| Phase 2 sealed confirmation | 0/157 against a baseline of 0/157 | `evidence/runs/phase2-sealed-v1` | That gain did not confirm. The split is closed. |
| Development, exact-fit v1 | 9/755 against a baseline of 2/755 | `evidence/runs/phase2-development-v1` | Same 755 training outputs as the later rows. |
| Bounded translation v2 | 12/755 | `evidence/runs/phase2-translation-development-v1` | Met its preregistered development rule. |
| Colour-specific shift v3 | 11/755 | `evidence/runs/phase2-color-specific-shift-development-v1` | Did not beat v2. 111 tasks hit the node cap. |
| Singleton colour shift v4 | 9/755 | `evidence/runs/phase2-color-singleton-shift-development-v1` | Did not beat v2. |
| Repeated local rule v5 | 5/755 | `evidence/runs/phase2-repeated-local-rule-development-v1` | Did not beat v2. |
| Compositional programs v6 | 14/755 | `evidence/runs/phase2-compositional-grid-programs-development-v1` | Best model-free development result in this snapshot. Met its rule of strictly more than 12/755. |

Submission `57073123` is the official Kaggle run of the frozen model-free v6 solver. The stored receipt is `evidence/submissions/official-submission-57073123.json`.

| Field | Value |
| --- | --- |
| Competition | `arc-prize-2026-arc-agi-2` |
| Ref | `57073123` |
| Public score | 0.00 |
| Private score | not returned |
| Status | complete |
| Description on the receipt | Frozen v6 compositional search. Both attempts. Offline. No model. |

## Length-3 compositions

A later development run searched compositions of three existing primitives on the same 755 outputs. Pairing the v6 attempt with a distinct translation attempt scored 21/755 before the extra depth. The preregistration required the paired length-3 score to be strictly greater than 21/755. The summary record is 23/755 paired. The same summary still records v6 alone at 14/755 and translation alone at 12/755. The gain over the paired baseline is two outputs, not a jump from 14 to 23 on one unchanged metric.

| File | Role |
| --- | --- |
| `evidence/runs/length3-composition-development-v1/PREREGISTRATION.json` | Frozen design |
| `evidence/runs/length3-composition-development-v1/summary.json` | Score summary |

The per-output traces and the code that produced them are not in this snapshot. They remain in the local experiment tree. This row is development evidence, not a leaderboard score.

## Neural public leaderboard notes

Later submissions adapted public community test-time-training baselines. The notebooks and weights are not in this repository. See `THIRD_PARTY.md`.

The project's own notes record these public leaderboard figures:

| Submission ref | Recorded public score | What the note calls it |
| --- | --- | --- |
| `57326591` | 29.86 | V7 Grids15-style submission |
| `57354906` | 30.56 | Dual-pass submission |

This repository does not contain the raw Kaggle score payload for those two refs. The figures above are the numbers written in the local experiment notes, not a new measurement made for this page. They are public-leaderboard scores. They are not a final ranking, a prize result, or a private-set score.

A separate notebook diagnostic on 120 public-evaluation tasks printed a fractional sum of 33.5. That printout is a local validation display. It is not submission `57326591`, not submission `57354906`, and not an official leaderboard score. The approximate figure of 33 matches that diagnostic, not a stored Kaggle public score.

## Model qualification

Candidate A is Qwen2.5-Coder-14B-Instruct-AWQ. The qualification branch records that the model loaded and generated, classified `PASS_WITH_KNOWN_METADATA_DISCREPANCY`, and that a five-task exposed probe parsed every grid and matched 2 exactly. Stage A did not become a successful benchmark. None of that is a competition score.

The state ledger is `docs/research/ARC_PROJECT_STATE.md`. The known hash mismatch on `config.json`, `generation_config.json`, and `tokenizer_config.json` is part of the record and was not edited away.

## What is still open

The hidden or final score for the competition submissions is not in this repository. When it is published, the right update is a new receipt next to `evidence/submissions/official-submission-57073123.json`, with the same fields the organizer returned, and a row on this page that names the submission ref.
