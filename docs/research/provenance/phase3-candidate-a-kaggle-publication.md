# Phase 3 Candidate A Kaggle publication provenance

This record describes the publication decision for the Candidate A Stage-A execution bundle. The private dataset was created and Kaggle status is ready. It does not report a Stage-A execution result or a Phase 3 completion tag.

The frozen Git source bundle is the seven files in `kaggle/stage-a-candidate-a/`. The canonical Kaggle uploadable dataset payload is six files. This publication procedure copies the frozen source bundle and does not modify it.

The canonical dataset is `mlhzer/arc-agi-2-candidate-a-stage-a-execution-bundle`. The earlier dataset `mlhzer/arc-agi-2-stage-a-source-bundle-5893488` is a separate repository/source bundle with exactly 77 files. It is not the canonical execution payload. Section J records that historical inventory.

## A. Source identity

- Repository: `mlhzer/arc-prize-2026-arc-agi-2`
- Pre-publication source commit: `01c78dabf0443fed01ae94223e1aecd291d7d966`
- The working tree was clean at verification of that commit.
- The seven frozen Git source files were byte-identical between `kaggle/stage-a-candidate-a/` and the local publication staging root. That staging identity includes `kernel-metadata.json` and is not the Kaggle dataset file inventory. The publication script checks the SHA-256 identity before any dataset creation command.

## B. Candidate A identity

- Model: Qwen2.5-Coder-14B-Instruct-AWQ
- Hugging Face source revision: `eb3172f06a6d6b3a15f08947b0668d782e4d2d2c`
- Artifact ID: `qwen2.5-coder-14b-instruct-awq-eb3172f06a6d6b3a15f08947b0668d782e4d2d2c`
- Frozen manifest SHA-256: `a0d6f8ee6eb0daf3666ff0174afe000651dc1597b0307394bfb12e8f13dcac73`
- Profile ID: `candidate-a-stage-a-greedy-v1`
- Profile SHA-256: `0F508204937B6BAC35C81F418475A8957C8AA210CE095CA723414DB5E4E16E12`

The profile SHA-256 is the hash of `candidate-a-profile.json`. It is not the frozen artifact manifest SHA-256.

## C. Kaggle environment

- Authenticated Kaggle username: `mlhzer`
- CLI: Kaggle CLI 2.2.4
- Exact attached model: `qwen-lm/qwen2.5-coder/transformers/14b-instruct-awq/1`
- Kaggle mounted model path actually observed: `/kaggle/input/models/qwen-lm/qwen2.5-coder/transformers/14b-instruct-awq/1`

## D. Provenance discrepancy

The Kaggle-mounted Candidate A differed from the frozen local Candidate A in:

- `config.json`
- `generation_config.json`
- `tokenizer_config.json`

The Kaggle-mounted version differs from the frozen offline Candidate A in three metadata/configuration files; the discrepancy was detected and characterized before execution.

The known Kaggle aggregate manifest SHA-256 for that mounted package is `1e7b464de6a968b8a865aca1b852f2b7619c921ecaa1b556160390cb57fe6a24`. That value does not replace the frozen manifest SHA-256 in section B.

The large safetensors shards and the tokenizer, vocabulary, merge, and index files matched the frozen artifact. Those files are `tokenizer.json`, `vocab.json`, `merges.txt`, and `model.safetensors.index.json`, together with the safetensors shards.

## E. Publication decision

- Kaggle dataset title: `ARC-AGI-2 | Candidate A Stage-A Execution Bundle`
- Dataset handle: `mlhzer/arc-agi-2-candidate-a-stage-a-execution-bundle`
- Creation is private only. The publication command does not pass `--public`.
- Model weights are excluded.
- The final upload root is intentionally flat.
- Reason for the flat structure: Kaggle CLI `--dir-mode zip` and `--dir-mode tar` upload directories as archives, and `--dir-mode skip` ignores directories. The Stage-A bundle therefore uses a flat upload root because `stage_a.py` resolves its companion files relative to itself.

`kaggle/publish_candidate_a_dataset.ps1` audits that flat staging directory by default. Dataset creation runs only with the explicit `-Create` switch, as `kaggle datasets create -p <flat-staging-root>`. The local staging root contains the seven frozen source files plus `dataset-metadata.json`. The created Kaggle dataset inventory is the six-file payload in section I.

## F. CLI metadata note

The installed Kaggle CLI 2.2.4 help text says `datasets-metadata.json` in its description of the dataset folder. The same CLI's dataset creation path reads `dataset-metadata.json`. `dataset-metadata.json` is the chosen canonical filename.

## G. License decision

- Repository and bundled source license: MIT-0
- Kaggle does not expose MIT-0 as a selectable dataset license.
- Kaggle metadata therefore uses `other`.
- The dataset description explicitly states that the bundled source is MIT-0.
- This decision does not change the repository license.

## H. Frozen Git source bundle SHA-256 record

This table is the frozen Git source bundle. It includes `kernel-metadata.json`. The Kaggle dataset inventory is the six-file payload in section I.

| File | SHA-256 |
| --- | --- |
| `candidate-a-artifact.json` | `FAED9E991ED7D9C9A0B81B591975D40D6B9B3041BCD1EC19A6D48314F861754C` |
| `candidate-a-profile.json` | `0F508204937B6BAC35C81F418475A8957C8AA210CE095CA723414DB5E4E16E12` |
| `compare_candidate_a_metadata.py` | `E8C478D9558773E208E0E868A1E29FF2D5A95708523B6F373DF563D8114C29DC` |
| `hf_causal_lm_gpu_benchmark.py` | `578A0970336D7AD313F2CC0615450A7D0950CF9F5E43E67DD2268D2CB02EBAB2` |
| `kernel-metadata.json` | `AEDD8295592FBC833E7F1D0CB7AFC24B1A789689EA9B03292F3D5338A87E49D4` |
| `stage_a.py` | `89C1EF279C404D6B7B5A451CE56C654D1BB73584E6510D96BEB21F60E3FB7EFF` |
| `verify_hf_model_package.py` | `B80D51EE64BE7DE57C8AE8CB18BF1E4B14ACB62B01D15A0A2A2F9B01676A3D52` |

## I. Kaggle dataset payload

Kaggle dataset handle: `mlhzer/arc-agi-2-candidate-a-stage-a-execution-bundle`.

Kaggle status: ready.

Observed Kaggle dataset file inventory: six files.

| File | Size in bytes | Creation time |
| --- | ---: | --- |
| `candidate-a-artifact.json` | 3795 | 2026-10-06 18:39:44.542000 |
| `candidate-a-profile.json` | 1203 | 2026-10-06 18:39:44.502000 |
| `compare_candidate_a_metadata.py` | 21340 | 2026-10-06 18:39:44.506000 |
| `hf_causal_lm_gpu_benchmark.py` | 35002 | 2026-10-06 18:39:44.517000 |
| `stage_a.py` | 4959 | 2026-10-06 18:39:44.596000 |
| `verify_hf_model_package.py` | 25812 | 2026-10-06 18:39:44.528000 |

`kernel-metadata.json` is not in that inventory. Kaggle CLI 2.2.4 `upload_files()` skips reserved dataset-upload names:

- `dataset-metadata.json`
- `datapackage.json`
- dataset-cover-image files
- `kernel-metadata.json`
- `model-metadata.json`
- `model-instance-metadata.json`

`kernel-metadata.json` remains in the frozen Git source bundle because it is required for Kaggle kernel push workflows, not Stage-A runtime execution. `stage_a.py` does not read it. The publisher keeps the filename unchanged and does not duplicate it under another name. In the audit it is classified as reserved Kaggle dataset-upload metadata, not as a missing execution file.

The local staging root therefore has seven source files plus `dataset-metadata.json`. The canonical Kaggle uploadable dataset payload is the six files listed above. `kernel-metadata.json` intentionally remains only in the frozen Git Stage-A bundle, because Kaggle reserves that filename during dataset upload. The frozen Git Stage-A bundle remains seven files.

## J. Historical source dataset

Historical dataset handle: `mlhzer/arc-agi-2-stage-a-source-bundle-5893488`.

Kaggle status: ready.

Observed historical Kaggle file inventory: exactly 77 files.

This dataset is a broad repository/source bundle. It is not the canonical execution dataset in section I.

Every listed path is rooted by the duplicated directory name `arc-prize-2026-arc-agi-2-58934880e43bc9d21d064137f24469a4df0b809d/arc-prize-2026-arc-agi-2-58934880e43bc9d21d064137f24469a4df0b809d/`, except for the eight additional paths named after that list. The directory name repeats the repository name and commit `58934880e43bc9d21d064137f24469a4df0b809d`. Sixty-nine files are inside that duplicated repository tree. Eight further files are outside it. Together those sets are the 77-file inventory.

The duplicated tree includes the Stage-A files present at that commit:

- `kaggle/stage-a-candidate-a/candidate-a-artifact.json`
- `kaggle/stage-a-candidate-a/candidate-a-profile.json`
- `kaggle/stage-a-candidate-a/hf_causal_lm_gpu_benchmark.py`
- `kaggle/stage-a-candidate-a/kernel-metadata.json`
- `kaggle/stage-a-candidate-a/stage_a.py`
- `kaggle/stage-a-candidate-a/verify_hf_model_package.py`

It also includes the research, evidence, and configuration files in that snapshot, including `docs/`, `evidence/runs/`, `configs/`, and `experiments/definitions/`.

`kernel-metadata.json` is present in this historical inventory on subdirectory paths. It is not a dataset-root file of that exact name. A second copy is one of the eight additional paths: `stage-a-candidate-a/kernel-metadata.json`.

The eight additional paths are:

- `compare_candidate_a_metadata.py`
- `stage-a-candidate-a/candidate-a-artifact.json`
- `stage-a-candidate-a/candidate-a-profile.json`
- `stage-a-candidate-a/compare_candidate_a_metadata.py`
- `stage-a-candidate-a/hf_causal_lm_gpu_benchmark.py`
- `stage-a-candidate-a/kernel-metadata.json`
- `stage-a-candidate-a/stage_a.py`
- `stage-a-candidate-a/verify_hf_model_package.py`

Relative paths inside the duplicated repository tree:

- `.editorconfig`
- `.gitattributes`
- `.gitignore`
- `ARC-AGI2-Execution-Strategy.md`
- `ARC-AGI2-Model-Selection-Protocol.md`
- `ARC-AGI2-Phase0-Audit.md`
- `BOOTSTRAP-SHA256.json`
- `LICENSE`
- `README.md`
- `START-HERE.md`
- `THIRD_PARTY.md`
- `configs/model-identity/candidate-a-artifact.json`
- `configs/model-identity/candidate-a-profile.json`
- `configs/phase1-development.json`
- `configs/phase2-experiment.json`
- `docs/audits/phase0-audit-request.md`
- `docs/audits/phase0-audit-result.md`
- `docs/audits/phase0-closeout.md`
- `docs/contracts/phase1-contracts.md`
- `docs/evaluation-policy.md`
- `docs/exposure-ledger.md`
- `docs/sources/competition-constraints.md`
- `docs/sources/data-source-manifest.json`
- `evidence/runs/phase1-baseline-identity-rotate180-v1/artifact-index.json`
- `evidence/runs/phase1-baseline-identity-rotate180-v1/manifest.json`
- `evidence/runs/phase1-baseline-identity-rotate180-v1/metrics.json`
- `evidence/runs/phase2-decision-v1/artifact-index.json`
- `evidence/runs/phase2-decision-v1/manifest.json`
- `evidence/runs/phase2-decision-v1/metrics.json`
- `evidence/runs/phase2-development-v1/artifact-index.json`
- `evidence/runs/phase2-development-v1/manifest.json`
- `evidence/runs/phase2-development-v1/metrics.json`
- `evidence/runs/phase2-sealed-v1/artifact-index.json`
- `evidence/runs/phase2-sealed-v1/manifest.json`
- `evidence/runs/phase2-sealed-v1/metrics.json`
- `experiments/definitions/phase1-baseline-identity-rotate180.yaml`
- `experiments/definitions/phase2-exact-fit-transform-search.yaml`
- `hf_causal_lm_gpu_benchmark.py`
- `kaggle/stage-a-candidate-a/candidate-a-artifact.json`
- `kaggle/stage-a-candidate-a/candidate-a-profile.json`
- `kaggle/stage-a-candidate-a/hf_causal_lm_gpu_benchmark.py`
- `kaggle/stage-a-candidate-a/kernel-metadata.json`
- `kaggle/stage-a-candidate-a/stage_a.py`
- `kaggle/stage-a-candidate-a/verify_hf_model_package.py`
- `run_phase2.py`
- `src/arc_solver/__init__.py`
- `src/arc_solver/baseline.py`
- `src/arc_solver/canon.py`
- `src/arc_solver/hypothesis.py`
- `src/arc_solver/io.py`
- `src/arc_solver/phase1_run.py`
- `src/arc_solver/phase2.py`
- `src/arc_solver/phase2_run.py`
- `src/arc_solver/phase2_split.py`
- `src/arc_solver/scoring.py`
- `src/arc_solver/split.py`
- `src/arc_solver/submission.py`
- `src/arc_solver/transforms.py`
- `src/arc_solver/types.py`
- `tests/test_baseline.py`
- `tests/test_gpu_benchmark_policy.py`
- `tests/test_model_package_verifier.py`
- `tests/test_official_data_optional.py`
- `tests/test_phase2.py`
- `tests/test_scoring_submission.py`
- `tests/test_split_config.py`
- `tests/test_stage_a_bundle.py`
- `tests/test_types_io.py`
- `verify_hf_model_package.py`

| | Historical source dataset | Canonical execution dataset |
| --- | --- | --- |
| Handle | `mlhzer/arc-agi-2-stage-a-source-bundle-5893488` | `mlhzer/arc-agi-2-candidate-a-stage-a-execution-bundle` |
| Observed inventory | exactly 77 files | six uploadable runtime/source files |
| Contents | duplicated repository tree, Stage-A files, `kernel-metadata.json`, and research, evidence, and configuration files | the six files in section I |
| `kernel-metadata.json` | present on subdirectory paths | absent from the dataset; it remains only in the frozen Git Stage-A bundle because Kaggle reserves that filename during dataset upload |
| Frozen Git Stage-A bundle | unchanged at seven files | unchanged at seven files |
