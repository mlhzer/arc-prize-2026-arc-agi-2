# Phase 3 Candidate A Kaggle publication provenance

This record describes the publication decision for the Candidate A Stage-A execution bundle. It does not report a dataset creation result, a measurement, or a Phase 3 completion tag.

The directory `kaggle/stage-a-candidate-a/` remains the frozen seven-file execution bundle. This publication procedure copies those files and does not modify them.

## A. Source identity

- Repository: `mlhzer/arc-prize-2026-arc-agi-2`
- Pre-publication source commit: `01c78dabf0443fed01ae94223e1aecd291d7d966`
- The working tree was clean at verification of that commit.
- The seven Stage-A files were byte-identical between `kaggle/stage-a-candidate-a/` and the publication staging directory. The publication script checks that identity by SHA-256 before any dataset creation command.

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

`kaggle/publish_candidate_a_dataset.ps1` audits that flat staging directory by default. Dataset creation runs only with the explicit `-Create` switch, as `kaggle datasets create -p <flat-staging-root>`.

## F. CLI metadata note

The installed Kaggle CLI 2.2.4 help text says `datasets-metadata.json` in its description of the dataset folder. The same CLI's dataset creation path reads `dataset-metadata.json`. `dataset-metadata.json` is the chosen canonical filename.

## G. License decision

- Repository and bundled source license: MIT-0
- Kaggle does not expose MIT-0 as a selectable dataset license.
- Kaggle metadata therefore uses `other`.
- The dataset description explicitly states that the bundled source is MIT-0.
- This decision does not change the repository license.

## H. Final seven-file SHA-256 record

| File | SHA-256 |
| --- | --- |
| `candidate-a-artifact.json` | `FAED9E991ED7D9C9A0B81B591975D40D6B9B3041BCD1EC19A6D48314F861754C` |
| `candidate-a-profile.json` | `0F508204937B6BAC35C81F418475A8957C8AA210CE095CA723414DB5E4E16E12` |
| `compare_candidate_a_metadata.py` | `E8C478D9558773E208E0E868A1E29FF2D5A95708523B6F373DF563D8114C29DC` |
| `hf_causal_lm_gpu_benchmark.py` | `578A0970336D7AD313F2CC0615450A7D0950CF9F5E43E67DD2268D2CB02EBAB2` |
| `kernel-metadata.json` | `AEDD8295592FBC833E7F1D0CB7AFC24B1A789689EA9B03292F3D5338A87E49D4` |
| `stage_a.py` | `89C1EF279C404D6B7B5A451CE56C654D1BB73584E6510D96BEB21F60E3FB7EFF` |
| `verify_hf_model_package.py` | `B80D51EE64BE7DE57C8AE8CB18BF1E4B14ACB62B01D15A0A2A2F9B01676A3D52` |
