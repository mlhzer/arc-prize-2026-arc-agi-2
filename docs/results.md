# Results

Kaggle scored three submissions. The private scores below are the hidden-test scores returned by the submissions API on 5 December 2026. They are not a prize ranking. The raw receipt is `evidence/submissions/kaggle-submissions-2026-12-05.json`.

| Submission | Public | Private | Code in this repository | What it is |
| --- | ---: | ---: | --- | --- |
| `57354906` | 30.56 | 25.00 | `submitted/57354906-dual-pass/` | Adapted [luxluxshan/arc2-nvarc-v1](https://www.kaggle.com/code/luxluxshan/arc2-nvarc-v1). Highest score. |
| `57326591` | 29.86 | 19.31 | `submitted/57326591-v7/` | Adapted [junaid512/arc-agi-31-11](https://www.kaggle.com/code/junaid512/arc-agi-31-11). |
| `57073123` | 0.00 | 0.00 | `src/arc_solver/` | Original model-free search. |

The two notebooks are the sources that were submitted. Each file's SHA-256 matches the preflight recorded at submit time, and the cell source matches the kernel currently stored on Kaggle. Both load [sorokin/qwen3_4b_grids15_sft139](https://www.kaggle.com/models/sorokin/qwen3_4b_grids15_sft139). The weights are not in this repository. `submitted/NOTICE.md` lists the changes that were added on top of the upstream methods.

[yusuketogashi/arc-baseline-rebuild](https://www.kaggle.com/code/yusuketogashi/arc-baseline-rebuild) was inspected and was not the source of either neural submission.

A notebook diagnostic on 120 public-evaluation tasks printed a fractional sum of 33.5. That printout is a local validation display. It is not submission `57326591`, not submission `57354906`, and not an official leaderboard score.

## Model-free solver

These figures come from `evidence/runs/`. They use official training tasks. Several of those tasks were already exposed to earlier inspection. A higher development number is not a leaderboard score and does not reopen the sealed split.

The metric is exact pass@2: a test output counts as correct when either attempt matches the solution grid. Ratios are correct outputs over outputs in that split, unless a row says otherwise.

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

Submission `57073123` is the official Kaggle run of that frozen v6 solver. Its earlier receipt, written before the private score was returned, is `evidence/submissions/official-submission-57073123.json`. The 5 December 2026 receipt supersedes it on the private score: 0.00.

## Length-3 compositions

A later development run searched compositions of three existing primitives on the same 755 outputs. Pairing the v6 attempt with a distinct translation attempt scored 21/755 before the extra depth. The preregistration required the paired length-3 score to be strictly greater than 21/755. The summary record is 23/755 paired. The same summary still records v6 alone at 14/755 and translation alone at 12/755. The gain over the paired baseline is two outputs, not a jump from 14 to 23 on one unchanged metric.

| File | Role |
| --- | --- |
| `evidence/runs/length3-composition-development-v1/PREREGISTRATION.json` | Frozen design |
| `evidence/runs/length3-composition-development-v1/summary.json` | Score summary |

The per-output traces and the runner that produced them are not in this snapshot. They remain in the local experiment tree. This row is development evidence, not a leaderboard score.

## Model qualification

Candidate A is Qwen2.5-Coder-14B-Instruct-AWQ. The qualification branch records that the model loaded and generated, classified `PASS_WITH_KNOWN_METADATA_DISCREPANCY`, and that a five-task exposed probe parsed every grid and matched 2 exactly. Stage A did not become a successful benchmark. None of that is a competition score.

The state ledger is `docs/research/ARC_PROJECT_STATE.md`. The known hash mismatch on `config.json`, `generation_config.json`, and `tokenizer_config.json` is part of the record and was not edited away.
