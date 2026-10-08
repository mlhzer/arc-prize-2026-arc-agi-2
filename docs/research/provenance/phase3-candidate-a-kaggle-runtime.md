# Phase 3 Candidate A Kaggle runtime

This record describes the Kaggle runtime used for Candidate A qualification. It does not report a Stage-A benchmark result.

## A. Runtime

- Python 3.13.15
- Executable: `/usr/bin/python3`
- PyTorch `2.11.0+cu128`
- Torch CUDA 12.8
- Transformers 5.16.1
- Accelerate 1.14.0
- CUDA available: true
- Four NVIDIA L4 GPUs
- Compute capability 8.9 on each GPU

## B. Model mount

The recorded model path is:

`/kaggle/input/models/qwen-lm/qwen2.5-coder/transformers/14b-instruct-awq/1`

The model source is `qwen-lm/qwen2.5-coder/transformers/14b-instruct-awq/1`. The candidate is Qwen2.5-Coder-14B-Instruct-AWQ, artifact `qwen2.5-coder-14b-instruct-awq-eb3172f06a6d6b3a15f08947b0668d782e4d2d2c`, frozen manifest SHA-256 `a0d6f8ee6eb0daf3666ff0174afe000651dc1597b0307394bfb12e8f13dcac73`.

`config.json`, `generation_config.json`, and `tokenizer_config.json` remain the known metadata discrepancy. This runtime record does not rewrite those files.

## C. Dataset identities

These dataset IDs stay as they are. Dataset canonicalization is a later checkpoint.

| Role | Dataset ID |
| --- | --- |
| Stage-A execution bundle | `mlhzer/arc-agi-2-candidate-a-stage-a-execution-bundle` |
| Runtime scripts | `mlhzer/arc-agi-2-candidate-a-runtime-scripts` |
| Offline GPTQModel dependencies | `mlhzer/arc-candidate-a-offline-dependencies` |

The historical 77-file dataset `mlhzer/arc-agi-2-stage-a-source-bundle-5893488` remains a separate source bundle. It is not the execution payload and it is not the dependency transport dataset.

The successful qualification run's full `/kaggle/input` directory listing is not retained in this repository. This record therefore does not assign additional dataset mount paths. The model path in section B is the recorded model mount.

## D. Dependency transport

The offline dependency dataset carries the six pinned artifacts. Kaggle's transport name for the wheel is `gptqmodel-6.0.3cu128torch2.11-cp313-cp313-linux_x86_64.offline`. The package identity remains `gptqmodel 6.0.3+cu128torch2.11`.

| Canonical filename | SHA-256 |
| --- | --- |
| `gptqmodel-6.0.3+cu128torch2.11-cp313-cp313-linux_x86_64.whl` | `cd52616d03a3cc83cb5cf3e081ee958598493195240c853ec428b60debed1d23` |
| `logbar-0.4.14.tar.gz` | `4ab9ad3896a297562937187204f5a84e81b869039848dd5ea19b1ad966fdf3fc` |
| `tokenicer-0.0.14.tar.gz` | `ef4d8346e1cc747f2c7854eb6510b6fe95d09941ed33b4a89ea1f1bbb7b849d0` |
| `device_smi-0.5.7.tar.gz` | `0e46ce3379e5e879d6a04b9266b9896cbbbfae3d62b22bba2ae2c9299b5a6469` |
| `defuser-0.0.28.tar.gz` | `e8cd3805dc9189a0ea8151b17eea9b8bc2223861b26687f85da7ed00803b7c40` |
| `pypcre-0.6.2.tar.gz` | `c6925d4a0af2fa27a24656bf02cac4d75e0a00fdf2c70a1b8d4cc99c32d0c57c` |

The wheel is 161,484,095 bytes. `gptqmodel/utils/hub.py` inside that wheel has SHA-256 `bd02396b9624edbb14217ede4a2de2fc9a79b89c4c649d84634474cfde5f521c`.

## E. Scripts

The canonical diagnostic is `kaggle/diagnostics/candidate_a_environment_qualification.py`.

- Commit: `827dd11c012e744f3a4756768a1ec12c2b538ae4`
- Size: 40,191 bytes
- SHA-256: `5e1553f6449c45a1ef0b11654db5b46f1bdb84750a55f463fb27ee6324259219`

The canonical installer is `kaggle/install_candidate_a_gptqmodel_offline.py`.

- Commit: `0896b41f07eb5731fd2c9e9ecc0ff2dea1fd7464`
- SHA-256: `44ed4619e9a2347d04f387efe7f40ab858eae225e571a25c4191e803f3d72b7e`

The installer checks the six transport hashes before any pip command. It materializes canonical filenames under `/kaggle/working`, refuses a `.offline` path as a pip input, and installs with `--isolated`, `--no-index`, `--no-deps`, and `--disable-pip-version-check`. Source distributions also use `--no-build-isolation`. It does not pass `--upgrade` or an index URL. It removes the temporary materialization directory after the run and records a cleanup error without replacing an earlier installation failure.

The runtime-script dataset is `mlhzer/arc-agi-2-candidate-a-runtime-scripts`. This checkpoint does not change that dataset.

## F. Qualification execution

The recorded diagnostic result is `PASS_WITH_KNOWN_METADATA_DISCREPANCY`, exit code 0.

| Output | Recorded size | SHA-256 |
| --- | --- | --- |
| `candidate_a_environment_qualification.json` | 16,263 bytes | not retained in the repository; not recomputed |
| `candidate_a_environment_qualification.md` | 952 bytes | not retained in the repository; not recomputed |
| `candidate_a_runtime_metadata_observation.json` | 10,415 bytes | not retained in the repository; not recomputed |

The recorded controlled load placed the model across GPUs 1, 2, and 3, with GPU 0 largely unused. Recorded load time was 184.15 seconds. Recorded generation time was 2.62 seconds. The controlled prompt was `Solve this ARC task:`, and generation began `Solve this ARC task: Given a string of lowercase letters, find`.

## G. Boundary

This runtime qualification does not establish Stage-A benchmark success, a score, or a competition result. The known metadata discrepancy stays in force. The Stage-A verifier is unchanged.
