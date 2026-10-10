# Candidate A environment qualification

Classification: `PASS_WITH_KNOWN_METADATA_DISCREPANCY`

The tiny greedy generation completed on GPU. The only load-bearing hash differences are in config.json, generation_config.json, and/or tokenizer_config.json. Those differences are not classified as corruption. Runtime hashes for config.json, tokenizer_config.json also differ from the previously observed Kaggle hashes.

Do not run the full Stage-A benchmark until this JSON and Markdown result has been reviewed.

Dataset: `/kaggle/input/datasets/mlhzer/arc-agi-2-candidate-a-stage-a-execution-bundle`

Model: `/kaggle/input/models/qwen-lm/qwen2.5-coder/transformers/14b-instruct-awq/1`

Identity: `KNOWN_METADATA_DISCREPANCY`

- `config.json` known_metadata_discrepancy
- `generation_config.json` known_metadata_discrepancy
- `tokenizer_config.json` known_metadata_discrepancy

This report is not a Stage-A benchmark result and not a competition score.
