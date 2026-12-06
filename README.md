# ARC-AGI-2

[![tests](https://github.com/mlhzer/arc-prize-2026-arc-agi-2/actions/workflows/tests.yml/badge.svg)](https://github.com/mlhzer/arc-prize-2026-arc-agi-2/actions/workflows/tests.yml)

Participant research and engineering repository for the official ARC Prize 2026 - ARC-AGI-2 Kaggle competition.

Participant: Mohamed El Houazer.

This is an independently maintained participant repository, not an official ARC Prize or Kaggle publication.

[Official competition](https://www.kaggle.com/competitions/arc-prize-2026-arc-agi-2).

ARC-AGI-2 gives a few examples of a grid transformation and asks for the exact output grid on a new input. A near miss scores nothing.

This is not an official ARC Prize or Kaggle repository.

## The scores Kaggle recorded

Three submissions were scored. The figures below are what the Kaggle submissions API returned on 5 December 2026. The private column is the hidden-test score. It is not a prize ranking. The receipt is `evidence/submissions/kaggle-submissions-2026-12-05.json`.

| Submission | Public | Private | What was submitted |
| --- | ---: | ---: | --- |
| [`57354906`](submitted/57354906-dual-pass/) | 30.56 | **25.00** | Adapted public NVARC+ notebook. Highest score. |
| [`57326591`](submitted/57326591-v7/) | 29.86 | **19.31** | Adapted public Grids15 notebook. |
| [`57073123`](src/arc_solver/) | 0.00 | 0.00 | Original model-free program search. |

```mermaid
flowchart TB
  subgraph original [Original code in src/arc_solver]
    pairs[Training pairs] --> search[Exact program search]
    search --> grids[Two exact grids]
    grids --> score0[Submission 57073123 private score 0.00]
  end
  subgraph adapted [Notebooks under submitted]
    upstream[Upstream notebook. Weights are not in this repo.] --> checks[Added here: mount check and 240-task check]
    checks --> scored[Private scores 25.00 and 19.31]
  end
```

The two adapted submissions produced the highest recorded hidden-test scores among the three entries documented here. Their notebooks in this repository are the sources that were submitted. Each file's SHA-256 matches the preflight recorded at submit time, and the cell source matches the kernel currently stored on Kaggle.

## What I wrote

`src/arc_solver/` is original. It searches for a short program that reproduces the training pairs, then emits exact grids. The tests cover scoring, submission shape, and each search family. That solver is submission `57073123`. On the hidden test it scored 0.00.

```mermaid
flowchart TB
  demos[Training pairs only. Test solutions are not read.] --> gen[Enumerate one program family]
  gen --> fit{Every training pair matches exactly}
  fit -->|yes| keep[Rank those programs]
  fit -->|no| drop[Discard]
  keep --> out[Write at most two grids]
  none[No exact fit] --> fallback[Identity and a 180-degree rotation]
  fallback --> out
```

Each family was a separate preregistered run: geometry with a colour map, translation, colour shifts, a repeated local rule, and compositions of one, two, or three steps. A program is kept only when it reproduces every training pair. The score is exact. A near miss counts as zero.

On the training development split the best recorded search in this snapshot is 14/755. A later length-3 summary reached 23/755 after pairing with translation. Those numbers are development measurements. They are not the leaderboard. The full table is [`docs/results.md`](docs/results.md).

A separate track checked whether Qwen2.5-Coder-14B could load in the Kaggle environment. It loaded, with a known metadata discrepancy. That is not a score.

## What I adapted

I did not invent the method behind the 25.00 private score.

**Submission `57354906`.** The dual-pass test-time-training recipe comes from [luxluxshan/arc2-nvarc-v1](https://www.kaggle.com/code/luxluxshan/arc2-nvarc-v1), Apache-2.0. The weights are [sorokin/qwen3_4b_grids15_sft139](https://www.kaggle.com/models/sorokin/qwen3_4b_grids15_sft139), Apache-2.0, and they are not in this repository. I added a hard stop when the model mount is missing, a check that a competition rerun emits 240 tasks, and an attribution banner.

**Submission `57326591`.** The solver is the Apache-2.0 Grids15 pipeline published as [junaid512/arc-agi-31-11](https://www.kaggle.com/code/junaid512/arc-agi-31-11), using the same Sorokin checkpoint. I did not rewrite the loader, decoder, or ensemble. I added the competition identity, the mount check, and the 240-task check.

[yusuketogashi/arc-baseline-rebuild](https://www.kaggle.com/code/yusuketogashi/arc-baseline-rebuild) was inspected during the work. It was not the source of either submission.

## Research record

The full table is [`docs/results.md`](docs/results.md). These are the results worth opening:

- An exact-fit gain of 2/164 on the decision split did not survive the sealed split, which scored 0/157. The sealed split stayed closed. Evidence: [`evidence/runs/phase2-decision-v1`](evidence/runs/phase2-decision-v1) and [`evidence/runs/phase2-sealed-v1`](evidence/runs/phase2-sealed-v1).
- The best model-free development search in this snapshot is compositional programs, 14/755. Evidence: [`evidence/runs/phase2-compositional-grid-programs-development-v1`](evidence/runs/phase2-compositional-grid-programs-development-v1).
- A later length-3 summary scored 23/755 after pairing with translation. The same summary still records composition alone at 14/755. That run is development evidence. Summary: [`evidence/runs/length3-composition-development-v1`](evidence/runs/length3-composition-development-v1).
- Qwen2.5-Coder-14B loaded in the Kaggle environment, with a known metadata discrepancy. That is not a score. Ledger: [`docs/research/ARC_PROJECT_STATE.md`](docs/research/ARC_PROJECT_STATE.md).
- The hidden-test receipt from 5 December 2026 is [`evidence/submissions/kaggle-submissions-2026-12-05.json`](evidence/submissions/kaggle-submissions-2026-12-05.json).

## Run the original solver

The tests use Python 3.12 and the standard library. No package install is required. The same command runs on every push.

```bash
python -m unittest discover -s tests -v
```

Official competition JSON is not in this repository. `docs/sources/data-source-manifest.json` names the files a local run expects after you have accepted the competition rules.

## License

Code and notes I wrote are MIT-0. See `LICENSE`.

The notebooks under `submitted/` remain Apache-2.0, with the upstream authors above. This repository does not relicense them, the competition data, or the model weights. See `THIRD_PARTY.md`.
