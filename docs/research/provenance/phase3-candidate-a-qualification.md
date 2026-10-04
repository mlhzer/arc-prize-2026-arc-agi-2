# Phase 3 Candidate A qualification

This record documents the Candidate A environment qualification after offline GPTQModel recovery. A later result is reported as a completed model load and a completed controlled generation, classified `PASS_WITH_KNOWN_METADATA_DISCREPANCY` with exit code 0. The notebook version, session, and output bytes of that later result have not been recovered. This record does not establish a Stage-A benchmark result, a score, or a competition result.

The earlier investigation remains `docs/research/provenance/phase3-candidate-a-awq-gptqmodel-dependency.md`, commit `d3ed9df9baff7a39a5ae35faf18835e5fdab13e0`. That document stops at `OFFLINE DEPENDENCY RECOVERY READY FOR INSTALLATION`. This document records what followed.

Two transcription errors in earlier checkpoint-preparation instructions were corrected before this record was written. Those mistaken strings are not artifact hashes. The SHA-256 values below are the hashes of the artifacts available for this checkpoint.

## A. Objective

Qualify the frozen Kaggle runtime so Candidate A can load through the Transformers 5.16.1 AWQ path and complete one controlled generation. The canonical diagnostic is the qualification gate. The Stage-A benchmark is a later gate.

## B. Initial failure

The canonical diagnostic `kaggle/diagnostics/candidate_a_environment_qualification.py` classified the first run as `FAIL`.

- The tokenizer loaded.
- The AWQ model did not load.
- Generation did not run.
- GPU placement did not complete because the model was not loaded.
- The load failed because Transformers 5.16.1 requires GPTQModel for this AWQ path and `gptqmodel` was not installed.

The retained notebook `research/kaggle/candidate-a-qualification/candidate-a-qualification-pre-gptqmodel.ipynb` is that historical failure. It is 76,829 bytes, SHA-256 `392db642012c9ba8225365e328c8f4f0adce19d6a77b4556c0616e8b990c7d65`. Its saved output contains `Classification: FAIL` and `Diagnostic exited with code: 1`. It does not contain `PASS_WITH_KNOWN_METADATA_DISCREPANCY` or exit code 0. The failure is preserved. It is not reclassified as a successful load. Section F compares its output sizes with the later narrative.

## C. Frozen runtime

- Python 3.13.15
- Executable: `/usr/bin/python3`
- PyTorch `2.11.0+cu128`
- Torch CUDA 12.8
- Transformers 5.16.1
- Accelerate 1.14.0
- CUDA available: true
- GPU count: 4
- GPUs: NVIDIA L4
- Compute capability: 8.9 on all four GPUs

## D. Candidate A identity

- Model: Qwen2.5-Coder-14B-Instruct-AWQ
- Artifact ID: `qwen2.5-coder-14b-instruct-awq-eb3172f06a6d6b3a15f08947b0668d782e4d2d2c`
- Frozen manifest SHA-256: `a0d6f8ee6eb0daf3666ff0174afe000651dc1597b0307394bfb12e8f13dcac73`
- Recorded model mount: `/kaggle/input/models/qwen-lm/qwen2.5-coder/transformers/14b-instruct-awq/1`

The known metadata discrepancy remains part of this identity. `config.json`, `generation_config.json`, and `tokenizer_config.json` differ from the frozen portable hashes. The weight shards and the tokenizer, vocabulary, merge, and index files were not the load failure. This checkpoint does not edit model metadata or model weights to remove the discrepancy.

| File | Frozen SHA-256 | Previously observed Kaggle SHA-256 |
| --- | --- | --- |
| `config.json` | `af62852325fc708a05ee3fba8b7b0c53d352e2689870bff176098347fefa8ad0` | `0c174aa8d52f5dec4e2e0d4b3ec4b1ff261d16bb80b58f03c1c06528e6ed6640` |
| `generation_config.json` | `ecb757011810ba01e0b9987c652f44108d10c2b13b791a035cca84d3537148b8` | `49472ee80149a1724e9e655debb3daa22115f42ee947507434e6ddd6fd9be100` |
| `tokenizer_config.json` | `959e7f1d9a1b7641a6d6ce05ca97b75c7894fcb66cbe5a040406458fb1128ee4` | `5b5d4f65d0acd3b2d56a35b56d374a36cbc1c8fa5cf3f3febbbfabf22f359583` |

## E. Dependency recovery

The selected GPTQModel build is `6.0.3+cu128torch2.11`.

| Artifact | Canonical filename | SHA-256 |
| --- | --- | --- |
| GPTQModel `6.0.3+cu128torch2.11` | `gptqmodel-6.0.3+cu128torch2.11-cp313-cp313-linux_x86_64.whl` | `cd52616d03a3cc83cb5cf3e081ee958598493195240c853ec428b60debed1d23` |
| LogBar `0.4.14` | `logbar-0.4.14.tar.gz` | `4ab9ad3896a297562937187204f5a84e81b869039848dd5ea19b1ad966fdf3fc` |
| TokeNicer `0.0.14` | `tokenicer-0.0.14.tar.gz` | `ef4d8346e1cc747f2c7854eb6510b6fe95d09941ed33b4a89ea1f1bbb7b849d0` |
| Device-SMI `0.5.7` | `device_smi-0.5.7.tar.gz` | `0e46ce3379e5e879d6a04b9266b9896cbbbfae3d62b22bba2ae2c9299b5a6469` |
| Defuser `0.0.28` | `defuser-0.0.28.tar.gz` | `e8cd3805dc9189a0ea8151b17eea9b8bc2223861b26687f85da7ed00803b7c40` |
| PyPcre `0.6.2` | `pypcre-0.6.2.tar.gz` | `c6925d4a0af2fa27a24656bf02cac4d75e0a00fdf2c70a1b8d4cc99c32d0c57c` |

The wheel is 161,484,095 bytes. Its GitHub release file is `https://github.com/ModelCloud/GPTQModel/releases/download/v6.0.3/gptqmodel-6.0.3%2Bcu128torch2.11-cp313-cp313-linux_x86_64.whl`.

Kaggle transport removes `+` from the uploaded wheel name. The transport filename is `gptqmodel-6.0.3cu128torch2.11-cp313-cp313-linux_x86_64.offline`. The transport dataset is `mlhzer/arc-candidate-a-offline-dependencies`. This checkpoint does not rename it.

The offline installer is `kaggle/install_candidate_a_gptqmodel_offline.py`, commit `0896b41f07eb5731fd2c9e9ecc0ff2dea1fd7464`, SHA-256 `44ed4619e9a2347d04f387efe7f40ab858eae225e571a25c4191e803f3d72b7e`. It verifies the transport hashes before installation, copies verified bytes to canonical `.whl` and `.tar.gz` names, and does not pass a `.offline` path to pip.

## F. Recorded qualification observations

The later result is reported as `PASS_WITH_KNOWN_METADATA_DISCREPANCY`, exit code 0. Its notebook version, session, and output bytes have not been recovered, so the observations below remain narrative from the earlier text of this record. This checkpoint does not recompute their SHA-256 values.

- GPTQModel import succeeded. The recorded version is `6.0.3`.
- `gptqmodel_exllamav2_awq_kernels` imported. The recorded exported symbols are `gemm_half_q_half_awq` and `make_q_matrix_awq`.
- The loaded class was `Qwen2ForCausalLM`.
- The recorded parameter count was 1,557,632,000.
- `model.quantization_method` was `QuantizationMethod.AWQ`.
- `model.is_quantized` was true.
- `embed_tokens` and layers 0–6 were on GPU 1.
- Layers 7–24 were on GPU 2.
- Layers 25–47, `norm`, `rotary_emb`, and `lm_head` were on GPU 3.
- GPU 0 was largely unused.
- Recorded model load time: 184.15 seconds.
- Recorded generation time: 2.62 seconds.

### Prompt

The canonical diagnostic, SHA-256 `5e1553f6449c45a1ef0b11654db5b46f1bdb84750a55f463fb27ee6324259219`, defines:

```python
TINY_USER_PROMPT = "Reply with the single word pong."
MAX_NEW_TOKENS = 8
```

An earlier version of this record stated that the controlled prompt was `Solve this ARC task:` and that generation began `Solve this ARC task: Given a string of lowercase letters, find`, and it attributed that sentence to the canonical diagnostic. That attribution is withdrawn. The sentence remains in the record as narrative. No retained output establishes that it came from the canonical diagnostic. The exact prompt used for the reported pass remains unverified.

### Output sizes

| Output | Later narrative | Retained failure notebook |
| --- | --- | --- |
| `candidate_a_environment_qualification.json` | 16,263 bytes | 15,898 bytes, `exists=True` |
| `candidate_a_environment_qualification.md` | 952 bytes | 859 bytes, `exists=True` |
| `candidate_a_runtime_metadata_observation.json` | 10,415 bytes | 10,415 bytes, `exists=True` |

The later narrative sizes have no retained files and no recomputed hashes. The failure-notebook sizes are saved stream output from the notebook named in section B. Both records mention a 10,415-byte observation file. That shared size does not establish that the two runs are the same run. The JSON and Markdown sizes differ, and the failure notebook's exit code is 1.

## G. Facts and interpretation

Retained facts are the failure notebook's `FAIL` classification, exit code 1, and output sizes; the canonical diagnostic prompt constant; the runtime inventory as recorded; the six artifact hashes; and the installer behavior in commit `0896b41f`. The later import, load, placement, timings, generation sentence, and classification `PASS_WITH_KNOWN_METADATA_DISCREPANCY` are recorded narrative. The notebook version, session, and output bytes of that later result are not retained facts.

Interpretation: the missing `gptqmodel` package explains the original `ImportError`. The later narrative describes an import, native-extension import, model load, and generation. That interpretation does not assign a benchmark score and does not select a Stage-A submission.

The exact patched `gptqmodel/utils/hub.py` bytes are a separate provenance limit. See `phase3-candidate-a-compatibility-patch.md`.

## H. What this qualification is

The reported later result is environment, dependency, native-backend, model-load, and controlled-generation qualification. Its execution provenance has not been recovered.

It is not a Stage-A benchmark success. It is not a competition result. The Stage-A runner and verifier were not changed by this qualification, and an earlier Stage-A attempt that failed the frozen-identity match remains a failed attempt.

## I. Reproducibility

- Canonical diagnostic: `kaggle/diagnostics/candidate_a_environment_qualification.py`
- Diagnostic commit: `827dd11c012e744f3a4756768a1ec12c2b538ae4`
- Diagnostic size: 40,191 bytes
- Diagnostic SHA-256: `5e1553f6449c45a1ef0b11654db5b46f1bdb84750a55f463fb27ee6324259219`
- Installer commit: `0896b41f07eb5731fd2c9e9ecc0ff2dea1fd7464`
- Installer SHA-256: `44ed4619e9a2347d04f387efe7f40ab858eae225e571a25c4191e803f3d72b7e`
- Pre-installation investigation: `d3ed9df9baff7a39a5ae35faf18835e5fdab13e0`

## J. Chronology

1. The retained pre-GPTQModel notebook records `FAIL` and exit code 1. The canonical diagnostic failed before generation because GPTQModel was absent.
2. Commit `d3ed9df` recorded the dependency investigation and left installation pending.
3. Commit `362d82c5d0c04265847e9658f38f89eae3128c00` added the offline installer.
4. Commit `0896b41f07eb5731fd2c9e9ecc0ff2dea1fd7464` bound that installer to the Kaggle transport filenames.
5. A later result is reported as `PASS_WITH_KNOWN_METADATA_DISCREPANCY`, exit code 0. Its execution provenance has not been recovered.
6. This checkpoint keeps that report, separates it from the canonical diagnostic prompt, and keeps the output-size discrepancy visible. It does not start Stage A.
