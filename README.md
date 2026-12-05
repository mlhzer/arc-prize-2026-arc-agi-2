# ARC-AGI-2 research

Independent research and engineering for the ARC Prize 2026 ARC-AGI-2 track, by Mohamed El Houazer.

This is not an official ARC Prize or Kaggle repository and is not affiliated with the ARC Prize Foundation, Kaggle, or the competition organizers.

The public leaderboard result from this work is modest. The private score is not available yet and will be added when the organizers publish it. Development measurements below are not leaderboard scores.

## What is here

A model-free solver that searches for a program consistent with the training pairs of a task, then emits exact grids. The search is small on purpose: geometry, colour maps, translation, and short compositions of grid operations. Every recorded run has a preregistration, an implementation commit, and a compact metrics file under `evidence/runs/`.

A separate track checked whether Qwen2.5-Coder-14B-Instruct-AWQ could be loaded in the Kaggle environment. That work is environment qualification. It is not a solver score. See `docs/research/ARC_PROJECT_STATE.md`.

Later competition submissions adapted public community baselines. Those notebooks, model weights, and competition data are not in this repository. The score record is in `docs/results.md`.

## Results in one page

| Record | Figure | What it is |
| --- | --- | --- |
| Best model-free development search | 14/755 | Compositional programs on the training development split |
| Later length-3 development summary | 23/755 paired | Same split. The run's own v6-only figure stays 14/755. Summary only |
| Sealed local confirmation | 0/157 | The earlier exact-fit gain did not confirm |
| Model-free Kaggle submission `57073123` | public 0.00 | Official public score. Private score was not returned |
| Neural public submissions, from project notes | 29.86 and 30.56 | Public leaderboard figures for refs `57326591` and `57354906` |
| Qwen2.5-Coder 14B qualification | load and generation passed, with a known metadata discrepancy | Not an ARC score |

Full distinctions, including what 33.5 was and was not, are in [`docs/results.md`](docs/results.md).

## Quick start

The solver and its tests use the Python standard library. Python 3.12 is the version used for the recorded runs. No package install is required to run the tests.

```powershell
python -m unittest discover -s tests -v
```

Official competition JSON is not included. `docs/sources/data-source-manifest.json` names the files a local run expects after you have accepted the competition rules. Tests that need those files skip them when the data directory is absent.

A development entry point looks like this, once the data directory exists:

```powershell
$env:PYTHONPATH = "src"
python run_phase2_composition.py
```

Read the matching file in `configs/` and `experiments/definitions/` before treating any output as a new result. The commands rewrite local artifacts; they do not recreate the frozen records in `evidence/runs/`.

## Repository map

- `src/arc_solver/` — the model-free solver.
- `tests/` — unit tests, including scoring and submission shape.
- `evidence/runs/` — compact metrics for each recorded run.
- `configs/` and `experiments/definitions/` — the experiment settings those runs used.
- `docs/evaluation-policy.md` — which measurements count as which kind of evidence.
- `docs/results.md` — the score record written for readers.
- `docs/sources/competition-constraints.md` — competition rules as reviewed for this project.
- `THIRD_PARTY.md` — what this license does not cover.
- `START-HERE.md` — workspace engineering notes.
- `AI-ONBOARDING.md` — internal handoff for a new coding session, not a results summary.

## What this repository does not contain

Competition data, model weights, Kaggle credentials, and third-party notebooks stay out of Git. Community neural baselines that were studied locally are not relicensed and are not published here. Machine-specific experiment notes stay in the local working tree.

## License

Original project-authored software and methods are MIT-0. See `LICENSE`.

That license does not relicense ARC or Kaggle data, model weights, or anyone else's code. `THIRD_PARTY.md` is the boundary.
