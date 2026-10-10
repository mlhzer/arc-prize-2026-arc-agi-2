# Candidate A hub.py patch

The procedure is the archived notebook cell 41. It was applied locally to `gptqmodel/utils/hub.py` extracted from the published wheel `gptqmodel-6.0.3cu128torch2.11-cp313-cp313-linux_x86_64.offline` before any model load.

- Wheel SHA-256: `cd52616d03a3cc83cb5cf3e081ee958598493195240c853ec428b60debed1d23`
- Original file: `hub/gptqmodel_utils_hub.py.original`, 1,118 bytes, SHA-256 `bd02396b9624edbb14217ede4a2de2fc9a79b89c4c649d84634474cfde5f521c`
- Patched file: `hub/gptqmodel_utils_hub.py.patched`, 1,082 bytes, SHA-256 `dac77da9a199f5b09ed35f400c50dc0ff03fd2259e4df9b43b00e086a85406eb`

The patch inserts `from huggingface_hub import create_repo, list_repo_tree` after the transformers hub import and removes the `create_repo` and `list_repo_tree` assignments taken from `transformers.utils.hub`. The Kaggle notebook repeats this check on the installed file and stops before model loading if either hash differs.
