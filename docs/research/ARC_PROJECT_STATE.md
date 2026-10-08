# ARC-AGI-2 project state

This is the handoff ledger for a fresh session. Git in this repository is the source of truth. Kaggle is execution evidence. Do not treat chat text as a newer authority than the commits and hashes below.

## Current position

- Project: ARC Prize 2026 / ARC-AGI-2
- Repository: `mlhzer/arc-prize-2026-arc-agi-2`
- Phase: Phase 3, Candidate A infrastructure
- Current gate: environment qualification is recorded. Dataset canonicalization is the next separate task. Stage A has not been successfully executed.

## Candidate A

- Model: Qwen2.5-Coder-14B-Instruct-AWQ
- Artifact ID: `qwen2.5-coder-14b-instruct-awq-eb3172f06a6d6b3a15f08947b0668d782e4d2d2c`
- Frozen manifest SHA-256: `a0d6f8ee6eb0daf3666ff0174afe000651dc1597b0307394bfb12e8f13dcac73`
- Profile ID: `candidate-a-stage-a-greedy-v1`
- Profile SHA-256: `0f508204937b6bac35c81f418475a8957c8aa210ce095ca723414db5e4e16e12`
- Recorded model mount: `/kaggle/input/models/qwen-lm/qwen2.5-coder/transformers/14b-instruct-awq/1`

## Frozen qualification runtime

- Python 3.13.15 at `/usr/bin/python3`
- PyTorch `2.11.0+cu128`
- Torch CUDA 12.8
- Transformers 5.16.1
- Accelerate 1.14.0
- Four NVIDIA L4 GPUs, compute capability 8.9

## Qualification result

`PASS_WITH_KNOWN_METADATA_DISCREPANCY`

Diagnostic exit code: 0

The recorded run imported GPTQModel 6.0.3, imported `gptqmodel_exllamav2_awq_kernels` with `gemm_half_q_half_awq` and `make_q_matrix_awq`, loaded `Qwen2ForCausalLM` as AWQ with 1,557,632,000 parameters, and completed a controlled generation. Recorded load time was 184.15 seconds. Recorded generation time was 2.62 seconds. The controlled prompt was `Solve this ARC task:`.

Output filenames and recorded sizes:

- `candidate_a_environment_qualification.json`, 16,263 bytes
- `candidate_a_environment_qualification.md`, 952 bytes
- `candidate_a_runtime_metadata_observation.json`, 10,415 bytes

Those output bytes are not in the repository. Their SHA-256 values were not recomputed for this ledger.

## What is proven

- The first canonical diagnostic run failed before generation because GPTQModel was absent.
- The six offline artifacts below match the listed SHA-256 values.
- The installer at commit `0896b41f07eb5731fd2c9e9ecc0ff2dea1fd7464` verifies transport hashes, materializes canonical filenames, and installs offline.
- The later qualification run recorded a successful import, native AWQ extension import, model load, controlled generation, and diagnostic status `PASS_WITH_KNOWN_METADATA_DISCREPANCY`.

## What is not proven

- Stage-A benchmark success
- A benchmark score
- A competition result
- Byte-for-byte recovery of the patched `gptqmodel/utils/hub.py`
- SHA-256 values for the three qualification output files

## Historical failures to keep

- The original qualification `FAIL` stays a failure. It is documented in `docs/research/provenance/phase3-candidate-a-awq-gptqmodel-dependency.md`.
- An earlier Stage-A attempt failed because the frozen-identity verifier did not uniquely match the mounted Candidate A. That attempt is not a successful benchmark. Do not weaken the verifier to absorb it.
- The known metadata discrepancy stays:

| File | Frozen SHA-256 | Previously observed Kaggle SHA-256 |
| --- | --- | --- |
| `config.json` | `af62852325fc708a05ee3fba8b7b0c53d352e2689870bff176098347fefa8ad0` | `0c174aa8d52f5dec4e2e0d4b3ec4b1ff261d16bb80b58f03c1c06528e6ed6640` |
| `generation_config.json` | `ecb757011810ba01e0b9987c652f44108d10c2b13b791a035cca84d3537148b8` | `49472ee80149a1724e9e655debb3daa22115f42ee947507434e6ddd6fd9be100` |
| `tokenizer_config.json` | `959e7f1d9a1b7641a6d6ce05ca97b75c7894fcb66cbe5a040406458fb1128ee4` | `5b5d4f65d0acd3b2d56a35b56d374a36cbc1c8fa5cf3f3febbbfabf22f359583` |

## Kaggle dataset IDs

Do not rename these in the next unrelated edit. Canonicalization is its own checkpoint.

- `mlhzer/arc-agi-2-candidate-a-stage-a-execution-bundle`
- `mlhzer/arc-agi-2-candidate-a-runtime-scripts`
- `mlhzer/arc-candidate-a-offline-dependencies`
- Historical source bundle, not the execution payload: `mlhzer/arc-agi-2-stage-a-source-bundle-5893488`

## Compatibility patch

Original `gptqmodel/utils/hub.py` from the verified wheel, SHA-256 `bd02396b9624edbb14217ede4a2de2fc9a79b89c4c649d84634474cfde5f521c`.

The qualification session bound `create_repo` and `list_repo_tree` from `huggingface_hub` 1.29.0 because Transformers 5.16.1 did not expose those two names on `transformers.utils.hub`. The intervention was operationally verified by the successful import, extension import, load, and generation.

Previously recorded patched-file SHA-256: `dac77da9a199f5b09ed35f400c50dc0ff03fd2259e4df9b43b00e086a85406eb`

Status: historically recorded; not independently reconstructable from currently available artifacts.

No patch file is in this repository. Do not invent one.

## Verified dependency hashes

| File | SHA-256 |
| --- | --- |
| `gptqmodel-6.0.3+cu128torch2.11-cp313-cp313-linux_x86_64.whl` | `cd52616d03a3cc83cb5cf3e081ee958598493195240c853ec428b60debed1d23` |
| `logbar-0.4.14.tar.gz` | `4ab9ad3896a297562937187204f5a84e81b869039848dd5ea19b1ad966fdf3fc` |
| `tokenicer-0.0.14.tar.gz` | `ef4d8346e1cc747f2c7854eb6510b6fe95d09941ed33b4a89ea1f1bbb7b849d0` |
| `device_smi-0.5.7.tar.gz` | `0e46ce3379e5e879d6a04b9266b9896cbbbfae3d62b22bba2ae2c9299b5a6469` |
| `defuser-0.0.28.tar.gz` | `e8cd3805dc9189a0ea8151b17eea9b8bc2223861b26687f85da7ed00803b7c40` |
| `pypcre-0.6.2.tar.gz` | `c6925d4a0af2fa27a24656bf02cac4d75e0a00fdf2c70a1b8d4cc99c32d0c57c` |

The wheel is 161,484,095 bytes. Kaggle transport filename: `gptqmodel-6.0.3cu128torch2.11-cp313-cp313-linux_x86_64.offline`.

Earlier checkpoint-preparation instructions contained two transcription errors. Those strings are not artifact hashes. Use the table above.

## Authoritative files

- Diagnostic: `kaggle/diagnostics/candidate_a_environment_qualification.py`
- Diagnostic SHA-256: `5e1553f6449c45a1ef0b11654db5b46f1bdb84750a55f463fb27ee6324259219`
- Diagnostic size: 40,191 bytes
- Diagnostic commit: `827dd11c012e744f3a4756768a1ec12c2b538ae4`
- Installer: `kaggle/install_candidate_a_gptqmodel_offline.py`
- Installer SHA-256: `44ed4619e9a2347d04f387efe7f40ab858eae225e571a25c4191e803f3d72b7e`
- Installer commit: `0896b41f07eb5731fd2c9e9ecc0ff2dea1fd7464`
- Pre-installation investigation: `docs/research/provenance/phase3-candidate-a-awq-gptqmodel-dependency.md` at `d3ed9df9baff7a39a5ae35faf18835e5fdab13e0`
- Qualification record: `docs/research/provenance/phase3-candidate-a-qualification.md`
- Compatibility record: `docs/research/provenance/phase3-candidate-a-compatibility-patch.md`
- Runtime record: `docs/research/provenance/phase3-candidate-a-kaggle-runtime.md`
- Publication record: `docs/research/provenance/phase3-candidate-a-kaggle-publication.md`

The untracked notebook `research/kaggle/candidate-a-qualification/candidate-a-qualification-pre-gptqmodel.ipynb` is pre-GPTQModel evidence. Do not delete it, stage it, or treat it as the successful qualification record.

## Freeze rules

- Do not modify the canonical diagnostic, the installer, the Stage-A runner, or the Stage-A verifier as part of ordinary documentation work.
- Do not edit model weights, model metadata, or model configuration to clear the known discrepancy.
- Do not commit the six dependency binaries.
- Do not rename the Kaggle datasets above until the canonicalization checkpoint.
- Do not create a Phase 3 result tag from this qualification.
- Do not start Stage A from this ledger alone.

## Next action

Write the separate dataset-canonicalization checkpoint. Map the current dataset IDs to any canonical IDs without deleting the historical datasets, and without claiming Stage A has run.

## Timeline

1. `827dd11c012e744f3a4756768a1ec12c2b538ae4` added the canonical qualification diagnostic.
2. The diagnostic failed on the missing GPTQModel import.
3. `d3ed9df9baff7a39a5ae35faf18835e5fdab13e0` recorded the dependency investigation. Installation was still pending.
4. `362d82c5d0c04265847e9658f38f89eae3128c00` added the offline installer.
5. `0896b41f07eb5731fd2c9e9ecc0ff2dea1fd7464` finalized Kaggle transport filenames in that installer.
6. Qualification recorded `PASS_WITH_KNOWN_METADATA_DISCREPANCY`.
7. The qualification recovery commit records that result. Stage A remains unrun.
