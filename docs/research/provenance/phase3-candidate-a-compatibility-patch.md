# Phase 3 Candidate A GPTQModel compatibility intervention

This record documents the GPTQModel 6.0.3 compatibility intervention used during Candidate A qualification on Transformers 5.16.1. It does not distribute a patched third-party file, and it does not claim that the patched bytes have been reconstructed.

## A. Incompatibility

After installation, GPTQModel 6.0.3 reached `gptqmodel/utils/hub.py`. That wrapper expected these names on `transformers.utils.hub`:

- `create_repo`
- `list_repo_tree`

Under the recorded Transformers 5.16.1 environment, those two names were not available there.

The wrapper could use these Transformers hub symbols:

- `cached_file`
- `has_file`
- `hf_hub_download`
- `snapshot_download`

The recorded `huggingface_hub` 1.29.0 provided `create_repo`, `list_repo_tree`, `HfApi.list_repo_files`, `HfApi.model_info`, and `HfApi.repo_info`.

## B. Original wrapper hash

`gptqmodel/utils/hub.py` extracted from the wheel `gptqmodel-6.0.3+cu128torch2.11-cp313-cp313-linux_x86_64.whl` has SHA-256:

`bd02396b9624edbb14217ede4a2de2fc9a79b89c4c649d84634474cfde5f521c`

The wheel SHA-256 is `cd52616d03a3cc83cb5cf3e081ee958598493195240c853ec428b60debed1d23`. The wheel is 161,484,095 bytes.

## C. Operational transformation

The qualification session bound `create_repo` and `list_repo_tree` from `huggingface_hub`, kept the four Transformers hub helpers that were present, and left the rest of the original wrapper in place:

```python
from transformers.utils import hub as transformers_hub
from transformers.utils import logging as transformers_logging
from huggingface_hub import create_repo, list_repo_tree

cached_file = transformers_hub.cached_file
has_file = transformers_hub.has_file
hf_hub_download = transformers_hub.hf_hub_download
snapshot_download = transformers_hub.snapshot_download

disable_progress_bar = transformers_logging.disable_progress_bar

_HF_API = list_repo_tree.__self__
```

This is an API-level record of the intervention. It is not a recovered copy of the patched file.

## D. Why the intervention stayed narrow

The change replaces the source of two missing hub symbols. It does not replace GPTQModel, Transformers, Torch, or the Candidate A checkpoint. It does not edit model weights, `config.json`, `generation_config.json`, or `tokenizer_config.json`. It is relevant to import and hub-client binding. It is not a change to the AWQ tensors.

The modified `hub.py` is a session-local third-party file. It is not canonical GPTQModel source, and this repository does not publish it as an upstream replacement.

## E. Operational verification

The intervention is treated as operationally verified because the qualification run then recorded all of the following:

- `gptqmodel` imported, version `6.0.3`
- `gptqmodel_exllamav2_awq_kernels` imported, with `gemm_half_q_half_awq` and `make_q_matrix_awq`
- `Qwen2ForCausalLM` loaded with `QuantizationMethod.AWQ` and `is_quantized` true
- controlled generation completed

Those outcomes are qualification evidence. They do not reconstruct the patched file.

## F. Historical patched hash

A previously recorded SHA-256 for the patched `hub.py` is:

`dac77da9a199f5b09ed35f400c50dc0ff03fd2259e4df9b43b00e086a85406eb`

Status: historically recorded; not independently reconstructable from currently available artifacts.

The patched bytes were not recovered from the Git repository, the local wheel, or the Kaggle notebook sources available during this checkpoint. This repository does not contain `kaggle/patches/gptqmodel-6.0.3-transformers-5.16.1-hub.patch`. No byte-for-byte patch artifact is claimed or distributed.
