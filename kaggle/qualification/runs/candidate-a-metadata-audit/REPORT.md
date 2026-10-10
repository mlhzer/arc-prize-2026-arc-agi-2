# Candidate A metadata discrepancy audit

No Kaggle run was started. Version 3 stays `PASS_WITH_KNOWN_METADATA_DISCREPANCY`. It should not be relabeled as a clean `PASS`.

The expected bytes are the Hugging Face revision `eb3172f06a6d6b3a15f08947b0668d782e4d2d2c` of `Qwen/Qwen2.5-Coder-14B-Instruct-AWQ`. Their hashes match the frozen manifest. The mounted bytes are the version-3 observation, and each recorded hash matches that file's own text.

Four fields differ. Architecture, quantization, special-token ids, the chat template, and the generation sampling fields do not.

| File | Field | Frozen | Mounted on version 3 | Class |
|---|---|---|---|---|
| `config.json` | `transformers_version` | `4.43.1` | `4.41.1` | Harmless metadata. A writer stamp. Not read as an acceptance check. |
| `generation_config.json` | `transformers_version` | `4.43.1` | `4.46.2` | Harmless metadata. Same kind of stamp. Sampling fields are identical, including `do_sample: true`, `temperature: 0.7`, `top_p: 0.8`, `top_k: 20`, and `repetition_penalty: 1.05`. |
| `config.json` | `max_window_layers` | `48` | `70` | Harmless for this load. Both files have `use_sliding_window: false`, so Qwen2 does not use this value. It would change which layers use a sliding window if that flag were turned on. |
| `tokenizer_config.json` | `model_max_length` | `32768` | `131072` | Behavior-affecting for tokenization. A prompt longer than 32,768 tokens can be truncated or warned at different lengths. The single-word `pong` generation did not reach that length. Special tokens, added-token ids, and the chat template are identical. |

Quantization on both `config.json` files is AWQ, 4 bits, group size 128, GEMM, zero-point true. `bos_token_id` is 151643 and `eos_token_id` is 151645. The generation EOS list is `[151645, 151643]` on both files. The qualification call passes `do_sample: false` explicitly, so the shared sampling defaults do not control that smoke test. `repetition_penalty` is shared, so it is not one of the differences; Transformers can still apply that shared value during greedy generation.

The diagnostic's older "previously observed Kaggle" constants do not match the version-3 hashes for `config.json` and `tokenizer_config.json`. Each constant differs by one hex character, and no retained file has those exact digests. Whether those constants are a transcription error or an older distinct snapshot is unresolved. It does not change the field comparison above.

A clean `PASS` requires the mounted bytes to match the frozen hashes. They do not. Keep `PASS_WITH_KNOWN_METADATA_DISCREPANCY`. Do not rewrite the mounted files to force a match.
