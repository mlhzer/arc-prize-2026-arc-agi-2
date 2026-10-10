# Candidate A Stage-A qualification, kernel version 3

Kernel: `mlhzer/candidate-a-stage-a-qualification`, `id_no` 138082853, version 3. Worker status: `COMPLETE`. Diagnostic classification: `PASS_WITH_KNOWN_METADATA_DISCREPANCY`, exit 0.

This is a qualified environment load and a tiny deterministic generation. It is not an ARC solver score and not a Stage-A benchmark.

The meta-tensor import failure from version 2 is resolved. `gptqmodel/nn_modules/exllamav3_torch.py` from GPTQModel 6.0.3+cu128torch2.11 was patched with the v7.0.0 `_half_scalar_from_bits` body (pull request 2825; unchanged in v7.5.0) before the diagnostic imported GPTQModel.

- Original module SHA-256: `99110c7544e948422a062fa7d5888e599fab327db11e16173404674697af555e` (14,298 bytes)
- Patched module SHA-256: `3d6fbcdb27212db5e20e58b11304c7f47392c18fe21e039e9b267ab05e4646f0` (15,158 bytes)
- `hub.py` original: `bd02396b9624edbb14217ede4a2de2fc9a79b89c4c649d84634474cfde5f521c`
- `hub.py` patched: `dac77da9a199f5b09ed35f400c50dc0ff03fd2259e4df9b43b00e086a85406eb`

Observed hardware: four NVIDIA L4 GPUs, same UUIDs as version 2. Torch 2.11.0+cu128, Transformers 5.16.1, Python 3.13.15, CUDA 12.8.

Model: `Qwen2ForCausalLM` at `/kaggle/input/models/qwen-lm/qwen2.5-coder/transformers/14b-instruct-awq/1`. Load 8.46 seconds. Peak allocated GPU memory 10,943,176,704 bytes. Prompt `Reply with the single word pong.`, `max_new_tokens` 8, `do_sample` false. Generation 1.27 seconds. Decoded output: `Pong`.

The diagnostic still records the known hash differences for `config.json`, `generation_config.json`, and `tokenizer_config.json`. Dataset slugs were requested at version 1; Kaggle stored them without the version suffix. Mounted file hashes matched the recorded version-1 payloads. No dataset was republished.
