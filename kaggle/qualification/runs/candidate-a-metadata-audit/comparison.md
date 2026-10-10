# Candidate A metadata comparison

Disposition: `MATERIAL_DIFFERENCE_REQUIRES_REVIEW`

At least one difference can affect loading, tokenization, or generation and is not fully overridden.

Candidate: `qwen2.5-coder-14b-instruct-awq-eb3172f06a6d6b3a15f08947b0668d782e4d2d2c`

Frozen manifest: `a0d6f8ee6eb0daf3666ff0174afe000651dc1597b0307394bfb12e8f13dcac73`

This report does not change the frozen artifact identity.

## config.json

- byte equal: False
- sha256 equal: False
- size equal: True
- canonical JSON equal: False
- offline sha256: `af62852325fc708a05ee3fba8b7b0c53d352e2689870bff176098347fefa8ad0`
- kaggle sha256: `0c174aa8d52f5dec4c2e0d4b3ec4b1ff261d16bb80b58f03c1c06528e6ed6640`
- offline bytes: 841
- kaggle bytes: 841

- `max_window_layers` changed [ARCHITECTURE]
  - offline: `48`
  - kaggle: `70`
  - Stage A: Not explicitly overridden by the frozen Stage-A generate() arguments.
- `transformers_version` changed [VERSION_METADATA]
  - offline: `4.43.1`
  - kaggle: `4.41.1`
  - Stage A: Version stamp in config.json. Not used as a Stage-A acceptance check.

## generation_config.json

- byte equal: False
- sha256 equal: False
- size equal: True
- canonical JSON equal: False
- offline sha256: `ecb757011810ba01e0b9987c652f44108d10c2b13b791a035cca84d3537148b8`
- kaggle sha256: `49472ee80149a1724e9e655debb3daa22115f42ee947507434e6ddd6fd9be100`
- offline bytes: 243
- kaggle bytes: 243

- `transformers_version` changed [VERSION_METADATA]
  - offline: `4.43.1`
  - kaggle: `4.46.2`
  - Stage A: Not read by the frozen Stage-A benchmark.

## tokenizer_config.json

- byte equal: False
- sha256 equal: False
- size equal: True
- canonical JSON equal: False
- offline sha256: `959e7f1d9a1b7641a6d6ce05ca97b75c7894fcb66cbe5a040406458fb1128ee4`
- kaggle sha256: `5b5d4f65d0acd3b2d56a35b56d374a36cbc1c8fa5cf3b3febbbfabf22f359583`
- offline bytes: 7305
- kaggle bytes: 7305

- `model_max_length` changed [TOKENIZATION]
  - offline: `32768`
  - kaggle: `131072`
  - Stage A: Profile context_limit is 32768, but the benchmark does not assign tokenizer.model_max_length from the profile.
