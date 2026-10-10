# Phase 3 Candidate A qualification

This record documents the Candidate A environment qualification after offline GPTQModel recovery. The downloaded notebook archived at evidence commit `426ec5ed123d5e7b6e6a33bbc43dd309f0faaf2d`, path `notebooks/arc-prize-2026-arc-agi-2-solver.ipynb`, SHA-256 `8f4af87682f943df572d98a2d6f82e497f23bb52ff320074668db4f44d97b57b`, separates a manual smoke test from a later diagnostic execution. This record does not establish a Stage-A benchmark result, a score, or a competition result.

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

## F. Archived notebook observations

The notebook has no Kaggle saved-version ID and no session ID. Its Kaggle metadata block says `accelerator` `none` and `isGpuEnabled` false. Cell 46's saved output records four NVIDIA L4 GPUs. That disagreement is unresolved.

### Cell 46 smoke test

Cell 46, execution count 16, busy 2026-10-08T14:40:37.854977Z, is not the canonical diagnostic. Its source sets:

```python
prompt = "Solve this ARC task:"
```

and calls `generate` with `max_new_tokens=8`, `do_sample=False`, `num_beams=1`, and `use_cache=True`. The saved output records `MODEL LOAD: PASS`, load time 184.15 seconds, `GENERATION: PASS`, generation time 2.62 seconds, and text beginning `Solve this ARC task: Given a string of lowercase letters, find`.

The canonical diagnostic, SHA-256 `5e1553f6449c45a1ef0b11654db5b46f1bdb84750a55f463fb27ee6324259219`, defines:

```python
TINY_USER_PROMPT = "Reply with the single word pong."
MAX_NEW_TOKENS = 8
```

An earlier version of this record attributed the cell 46 sentence to that diagnostic. That attribution is withdrawn.

### Cell 47 diagnostic execution

Cell 47, execution count 17, busy 2026-10-08T14:48:20.601222Z, executes `/kaggle/working/candidate_a_environment_qualification.py` after checking that the file is 40,191 bytes. The saved output records `PASS_WITH_KNOWN_METADATA_DISCREPANCY`, `Diagnostic exited with code: 0`, and these sizes:

| Output | Cell 47 reported size | Retained failure notebook |
| --- | --- | --- |
| `candidate_a_environment_qualification.json` | 16,263 bytes | 15,898 bytes, `exists=True` |
| `candidate_a_environment_qualification.md` | 952 bytes | 859 bytes, `exists=True` |
| `candidate_a_runtime_metadata_observation.json` | 10,415 bytes | 10,415 bytes, `exists=True` |

The three cell 47 files are not in the archive. Their hashes were not recorded. The shared 10,415-byte observation size does not show that cell 47 and the failure notebook are the same run.

Cell 21, busy 2026-10-08T13:50:43.130482Z, records the working diagnostic SHA-256 `5e1553f6449c45a1ef0b11654db5b46f1bdb84750a55f463fb27ee6324259219` and size 40,191 bytes. Cell 47 ran about 58 minutes later and checked size only. This record does not claim the hash was verified at the time of the exit code 0 run.

Earlier notes also describe GPTQModel 6.0.3, the native AWQ kernel import, `Qwen2ForCausalLM`, parameter count 1,557,632,000, and a device placement across GPUs 1, 2, and 3. Those details are not restated here as newly extracted cell 46 lines.

## G. Facts and interpretation

Retained facts now include the archived notebook's cell 46 smoke test and cell 47 diagnostic classification, plus the failure notebook's `FAIL` classification and exit code 1. The canonical diagnostic prompt constant, the six artifact hashes, and the installer behavior in commit `0896b41f` remain source facts. The cell 47 output-file bytes, a Kaggle saved-version ID, and the patched `hub.py` bytes are not retained.

Interpretation: the missing `gptqmodel` package explains the original `ImportError`. Cell 46 shows a later load and a short generation with its own prompt. Cell 47 shows the diagnostic classification after a size check. That interpretation does not assign a benchmark score and does not select a Stage-A submission.

The exact patched `gptqmodel/utils/hub.py` bytes are a separate provenance limit. See `phase3-candidate-a-compatibility-patch.md`.

## H. What this qualification is

The archived notebook is environment, dependency, native-backend, model-load, and controlled-generation qualification. It does not identify a Kaggle saved version.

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
5. Evidence commit `426ec5ed123d5e7b6e6a33bbc43dd309f0faaf2d` archives the downloaded notebook. Cell 46 records the smoke test. Cell 47 records `PASS_WITH_KNOWN_METADATA_DISCREPANCY` and exit code 0 after a size check, not a contemporaneous hash check.
6. This checkpoint cites that archive, keeps the prompt distinction, and keeps the output-size discrepancy visible. It does not start Stage A.
