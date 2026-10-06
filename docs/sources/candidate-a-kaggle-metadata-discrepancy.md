# Candidate A / Kaggle metadata discrepancy

The frozen offline Candidate A artifact remains
`qwen2.5-coder-14b-instruct-awq-eb3172f06a6d6b3a15f08947b0668d782e4d2d2c`.
Its portable manifest remains
`a0d6f8ee6eb0daf3666ff0174afe000651dc1597b0307394bfb12e8f13dcac73`.
This note does not replace those hashes.

During Stage-A setup, a Kaggle-mounted resource was observed at
`/kaggle/input/models/qwen-lm/qwen2.5-coder/transformers/14b-instruct-awq/1`.
The package verifier reported byte mismatches for `config.json`,
`generation_config.json`, and `tokenizer_config.json` before GPU benchmarking.
It did not report mismatches for the safetensors shards, `tokenizer.json`,
`vocab.json`, `merges.txt`, or `model.safetensors.index.json`.

Those facts show only that the mounted package is not byte-for-byte identical
to the frozen offline artifact in those three metadata files. They do not
show that the mounted resource was altered, damaged, or incorrectly published.

The exact mounted file bytes were not retained in this repository. A semantic
diff therefore cannot be completed from the hash report alone.
`kaggle/stage-a-candidate-a/compare_candidate_a_metadata.py` compares exact
bytes from either a model directory or an `observed_runtime_snapshot`. Run
`--emit-observation` on the mounted directory to capture that snapshot. Do
not reconstruct the files from a summary.

The frozen Stage-A profile forces greedy decoding (`do_sample: false`) and
preserves `generation_config.eos_token_id`. It does not assign
`tokenizer.model_max_length`, and it does not pass `repetition_penalty` into
`generate()`. Those distinctions have to be read from the exact files.
