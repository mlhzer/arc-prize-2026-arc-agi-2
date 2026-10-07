# Phase 3 Candidate A AWQ GPTQModel dependency

This record documents the investigation of the Candidate A Kaggle AWQ load failure. It does not report a successful dependency repair, a completed model load, or a Stage-A result.

Status: `OFFLINE DEPENDENCY RECOVERY READY FOR INSTALLATION`.

The six artifacts below have been independently SHA-256 verified. Runtime installation and model qualification remain pending. The canonical diagnostic `kaggle/diagnostics/candidate_a_environment_qualification.py` was not modified.

## A. Scope

- Repository: `mlhzer/arc-prize-2026-arc-agi-2`
- Competition: ARC-AGI-2
- Candidate: Qwen2.5-Coder-14B-Instruct-AWQ
- Artifact ID: `qwen2.5-coder-14b-instruct-awq-eb3172f06a6d6b3a15f08947b0668d782e4d2d2c`
- Frozen manifest SHA-256: `a0d6f8ee6eb0daf3666ff0174afe000651dc1597b0307394bfb12e8f13dcac73`
- Kaggle model source: `qwen-lm/qwen2.5-coder/transformers/14b-instruct-awq/1`
- Internet: off

The qualification notebook output recorded Python 3.13.15, PyTorch `2.11.0+cu128`, CUDA 12.8, Transformers 5.16.1, and four NVIDIA L4 GPUs at compute capability 8.9. A later package inventory, not present in that notebook output, recorded Accelerate 1.14.0, NumPy 2.1.3, setuptools 81.0.0, and wheel 0.48.0.

## B. Initial qualification

The canonical qualification diagnostic classified the run as `FAIL`.

- The tokenizer loaded.
- The AWQ model did not load.
- Generation did not run.
- GPU placement could not qualify because the model was not loaded.
- CUDA was available and four L4 GPUs were visible.
- The load-bearing weight shards, `model.safetensors.index.json`, `tokenizer.json`, `vocab.json`, and `merges.txt` matched the frozen artifact.
- `config.json`, `generation_config.json`, and `tokenizer_config.json` differed. Those three differences were already known and were not the load failure.
- The load failed with `ImportError: Loading an AWQ quantized model requires gptqmodel`.
- `gptqmodel` was not installed. `autoawq`, `awq`, `auto_gptq`, `llmcompressor`, and `bitsandbytes` were also absent.

A separate local integrity check of `Models/qwen2.5_14b_4bit_kaggle_v1` found exact matches for the three safetensors shards, `model.safetensors.index.json`, `tokenizer.json`, `vocab.json`, `merges.txt`, and `config.json`. That check is not a Kaggle load result.

## C. Root-cause evidence

Transformers 5.16.1 `src/transformers/quantizers/quantizer_awq.py` makes GPTQModel mandatory for AWQ loading.

`AwqQuantizer.validate_environment()` raises `ImportError` when `is_gptqmodel_available()` is false. `is_gptqmodel_available()` only tests whether the `gptqmodel` package imports. The same file then imports `gptqmodel.utils.model.hf_gptqmodel_post_init` from `_process_model_after_weight_loading()` and calls it with `use_act_order`.

The missing package is therefore a Transformers 5.16.1 loader requirement, not evidence that the checkpoint bytes are corrupt.

## D. Version investigation

As of the PyPI project metadata for all 63 `gptqmodel` releases through 7.5.0, every published file is an sdist. `pip install gptqmodel==6.0.3` selects that sdist, not a prebuilt CUDA wheel. GitHub release `ModelCloud/GPTQModel` `v6.0.3` publishes ABI-specific wheels. The wheel names encode CUDA and Torch versions.

The runtime constraints were CPython 3.13, Linux x86_64, Torch 2.11, CUDA 12.8, and AWQ on L4 (compute capability 8.9).

Releases 5.0.0 through 5.7.0 have CPython 3.13 CUDA 12.8 wheels only for Torch 2.8 and 2.9. Release 5.8.0 adds Torch 2.10, not 2.11. Release 7.5.0 has no wheel. Among the ModelCloud/GPTQModel GitHub release assets enumerated through v7.5.0, the only wheel matching CPython 3.13, Linux x86_64, CUDA 12.8, and Torch 2.11 is:

`gptqmodel-6.0.3+cu128torch2.11-cp313-cp313-linux_x86_64.whl`

Its `METADATA` requires `torch>=2.8.0` and `transformers>=5.4.0`. Installed Torch 2.11.0+cu128 and Transformers 5.16.1 satisfy those lower bounds. The metadata does not require replacing either package. It does pin `numpy==2.2.6` for Python older than 3.14. That pin must not be applied: the image NumPy is 2.1.3, and the import path only needs `import numpy`.

## E. Wheel decision

The selected artifact is the GitHub wheel above, not the PyPI sdist named `gptqmodel==6.0.3`. The sdist would compile extensions. The wheel is already built for this interpreter, platform, CUDA major version, and Torch release. Its tag is `cp313-cp313-linux_x86_64`, its version string is `6.0.3+cu128torch2.11`, and `Root-Is-Purelib` is false.

The wheel contains `gptqmodel/utils/model.py` with `hf_gptqmodel_post_init`. That function accepts the Transformers call because `quantize_config` and `max_input_length` have defaults.

## F. AWQ backend hypothesis

Static tracing of Transformers 5.16.1 `integrations/awq.py` and GPTQModel `gptqmodel/utils/importer.py` gives this order for AWQ format `gemm` with backend `auto`. The checkpoint has `version: gemm`, `zero_point: true`, and no backend field, so Transformers uses `auto` and GPTQModel treats the checkpoint as asymmetric (`sym=False`). `device_map={"": 0}` normalizes to CUDA when CUDA is present.

| Priority | Kernel | Static result |
| --- | --- | --- |
| 110 | `HFKernelAwqLinear` | Not available offline. `validate_once()` imports `kernels` and would fetch `kernels-community/quantization-gptq`. |
| 100 | `AwqMacheteQuantLinear` | Unsuitable. The wheel has no `gptqmodel_machete_kernels` extension, and Machete requires compute capability 9.0 or newer. L4 is 8.9. |
| 90 | `AwqMarlinQuantLinear` | Incompatible with this checkpoint. Marlin AWQ allows only `sym=True`. The Marlin extension is present and would accept compute capability 8.9, but the symmetry check rejects it. |
| 80 | `AwqExllamaV2QuantLinear` | Expected viable precompiled path. It allows `sym=False`, group size 128, 4-bit, Linux, and CUDA. The wheel contains `gptqmodel_exllamav2_awq_kernels.cpython-313-x86_64-linux-gnu.so`. Qwen2.5-14B widths 5120, 1024, and 13824 are divisible by 32, which this class requires. |
| 60 | `AwqGEMMQuantLinear` | Fallback only. Its runtime check JIT-compiles CUDA sources through `torch.utils.cpp_extension.load`. |

This backend choice is an experimental hypothesis until a runtime load confirms it. `AwqExllamaV2QuantLinear.validate_once()` does not check that the extension loaded. If the shared object fails to load, `post_init()` raises `ModuleNotFoundError` instead of falling through to the JIT GEMM kernel.

The ExLlama AWQ extension links `libcudart.so.12` and the installed Torch libraries (`libc10.so`, `libc10_cuda.so`, `libtorch.so`, `libtorch_cuda.so`, `libtorch_cpu.so`, `libtorch_python.so`). It does not list `libnvrtc`. The precompiled path does not require a compiler after the wheel is installed. The JIT GEMM fallback would.

## G. Native build tools

A later read-only native-environment audit, separate from the qualification notebook output, found gcc/g++, cmake, ninja, pkg-config, the PCRE2 runtime libraries and development headers, setuptools 81.0.0, and wheel 0.48.0. Those tools matter only for building `pypcre`. They are not required to load the GPTQModel wheel.

## H. Minimal import dependencies

Importing `gptqmodel` executes `gptqmodel/__init__.py`, which imports the model registry, quantization config, and logger. These imports run before `hf_gptqmodel_post_init`:

- `logbar`, from `gptqmodel/utils/logger.py`
- `pcre`, from `gptqmodel/quantization/config.py`, `gptqmodel/models/base.py`, and `gptqmodel/utils/model.py`
- `tokenicer`, from `gptqmodel/models/base.py`
- `device_smi`, from `gptqmodel/utils/device.py`, imported by `gptqmodel/models/base.py`
- `defuser`, from `gptqmodel/models/loader.py`, imported by `gptqmodel/models/base.py`
- `datasets`, from `gptqmodel/models/base.py`

`datasets` 4.8.5, `pyarrow` 23.0.1, and `dill` 0.4.1 are already installed and meet the declared minimums. `kernels`, `torchao`, `maturin`, and `protobuf` are declared by the wheel but are not on this import path. `protobuf` 5.29.5 is below the declared `>=7.34.0` and is not imported. It must not be upgraded for this repair.

## I. Selected artifacts

Local transport directory, untracked:

`kaggle/dependencies/candidate_a_gptqmodel_6_0_3/`

| Artifact | Source | Filename | SHA-256 |
| --- | --- | --- | --- |
| GPTQModel `6.0.3+cu128torch2.11` | GitHub release `v6.0.3` | `gptqmodel-6.0.3+cu128torch2.11-cp313-cp313-linux_x86_64.whl` | `cd52616d03a3cc83cb5cf3e081ee958598493195240c853ec428b60debed1d23` |
| LogBar `0.4.14` | PyPI sdist | `logbar-0.4.14.tar.gz` | `4ab9ad3896a297562937187204f5a84e81b869039848dd5ea19b1ad966fdf3fc` |
| TokeNicer `0.0.14` | PyPI sdist | `tokenicer-0.0.14.tar.gz` | `ef4d8346e1cc747f2c7854eb6510b6fe95d09941ed33b4a89ea1f1bbb7b849d0` |
| Device-SMI `0.5.7` | PyPI sdist | `device_smi-0.5.7.tar.gz` | `0e46ce3379e5e879d6a04b9266b9896cbbbfae3d62b22bba2ae2c9299b5a6469` |
| Defuser `0.0.28` | PyPI sdist | `defuser-0.0.28.tar.gz` | `e8cd3805dc9189a0ea8151b17eea9b8bc2223861b26687f85da7ed00803b7c40` |
| PyPcre `0.6.2` | PyPI sdist | `pypcre-0.6.2.tar.gz` | `c6925d4a0af2fa27a24656bf02cac4d75e0a00fdf2c70a1b8d4cc99c32d0c57c` |

LogBar, TokeNicer, Device-SMI, and Defuser are pure Python. PyPcre builds a C extension and has no runtime `Requires-Dist`. Defuser requires `pypcre` and an unpinned `transformers`. A normal pip solve of Defuser must not be allowed to replace Transformers 5.16.1. PyPcre must be built with `--no-build-isolation` so pip does not download another setuptools. The image setuptools 81.0.0 is inside the sdist build bounds.

## J. Artifact policy

The six files are local transport and cache artifacts. They must not be committed as ordinary Git blobs. `.gitignore` already ignores `*.tar.gz`. It does not ignore `*.whl`, and this repository does not track Git LFS objects, so the wheel would become a normal blob if the directory were staged.

Tracked provenance may record names, sources, hashes, and the installation procedure. The bytes stay untracked. This record does not claim that the dependency repair has succeeded.

## K. Current status

`OFFLINE DEPENDENCY RECOVERY READY FOR INSTALLATION`.

The six artifacts have been independently SHA-256 verified, but runtime installation and model qualification remain pending.

## L. Next validation gates

1. Offline installation of the six artifacts without changing Torch 2.11.0+cu128, Transformers 5.16.1, Accelerate 1.14.0, or NumPy 2.1.3.
2. Import verification: `pcre`, `logbar`, `tokenicer`, `device_smi`, `defuser`, `gptqmodel.utils.model.hf_gptqmodel_post_init`, and `gptqmodel_exllamav2_awq_kernels`.
3. Native-extension verification that the ExLlama AWQ shared object loads against the installed Torch CUDA libraries.
4. Confirmation that `kaggle/diagnostics/candidate_a_environment_qualification.py` is unchanged.
5. One deterministic greedy generation from that canonical diagnostic, with `max_new_tokens` 8.
6. A reviewed qualification JSON and Markdown result before any full Stage-A benchmark.
