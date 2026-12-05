# Notice for the submitted notebooks

The notebooks in this directory are the competition submissions. They are adaptations of public notebooks under the Apache License 2.0. They are not relicensed as MIT-0.

| Path | Submission | Upstream | Upstream license |
| --- | --- | --- | --- |
| `57354906-dual-pass/arc-lab-nvarcplus-dualpass-submit.ipynb` | `57354906` | [luxluxshan/arc2-nvarc-v1](https://www.kaggle.com/code/luxluxshan/arc2-nvarc-v1) | Apache-2.0 |
| `57326591-v7/arc-lab-v7-competition-submit.ipynb` | `57326591` | [junaid512/arc-agi-31-11](https://www.kaggle.com/code/junaid512/arc-agi-31-11) | Apache-2.0 |

Both notebooks load [sorokin/qwen3_4b_grids15_sft139](https://www.kaggle.com/models/sorokin/qwen3_4b_grids15_sft139), also Apache-2.0. The weights are not included.

Apache-2.0 terms: <https://www.apache.org/licenses/LICENSE-2.0>

Changes made before submission, and not present as the upstream method itself:

- `57354906`: attribution banner, a hard stop if the model mount is missing, and a check that a competition rerun writes 240 tasks. The dual-pass recipe is the upstream notebook's.
- `57326591`: competition identity, a hard stop if the model mount is missing, and a check that a competition rerun queues and writes 240 tasks. The loader, decoder, and ensemble were copied forward.
