# Third-party material

SPDX-License-Identifier for original project-authored software and methods:
`MIT-0` (`LICENSE`).

This project license does **not** relicense:

- ARC / Kaggle competition data;
- Qwen or other model artifacts and weights;
- reference or competitor notebooks under `Codes/`;
- externally authored papers or official pages;
- any other third-party artifact.

Competition data, model packages, local official snapshots, and quarantined
reference implementations remain outside Git.

## Official competition data

Local extracted files are described by
`docs/sources/data-source-manifest.json`.

Kaggle Rules describe competition-data access as Apache-2.0 and also restrict
redistribution to persons who have not accepted the competition rules. The
data are not committed and are not redistributed by this repository.

## Candidate A

Local and upstream package material for
`Qwen/Qwen2.5-Coder-14B-Instruct-AWQ` revision
`eb3172f06a6d6b3a15f08947b0668d782e4d2d2c` declare Apache-2.0.

That license fact is not competition eligibility. Official OSAID / open-weight
wording currently conflicts with a pretrained-model incompatible-license
carve-out. Eligibility remains unresolved until the later host-clarification
and Kaggle Stage A gates.

## Quarantined `Codes/` references

Inspected Phase-0 artifacts remain research evidence only. They are not
project source.

- Most notebooks have no established redistribution license.
- One notebook claims Apache-2.0 for its original code, but no complete
  license or NOTICE accompanies the file.
- Do not copy those sources into the tracked repository.
- Do not claim rights that have not been established.

## Unresolved official license conflict

ARC Prize pages currently say authored code and methods must be open-sourced
under a permissive public-domain license such as CC0 or MIT-0, while
third-party code must at least be under a shareable OSI license.

Kaggle Rules currently say a winning submission and its source are licensed
under CC-BY-4.0 and an OSI-approved license that does not limit commercial
use, and they also include OSAID-style system/model/weight language plus a
pretrained-model carve-out.

See `docs/sources/competition-constraints.md`. This repository may later
add or dual-license specific competition-release artifacts if required by
authoritative organizer clarification. MIT-0 alone does not resolve every
future prize or winner obligation.

## Qualification branch

`candidate-a-stage-a-qualification` keeps small excerpts of GPTQModel files so
the metadata-discrepancy record can be checked. Those excerpts retain their
Apache-2.0 SPDX headers and ModelCloud copyright lines. They are not
relicensed as MIT-0. The same branch also keeps a short Apache-2.0 EXL3
reference file used to document one load failure. Publishing that branch does
not publish model weights.

## Community neural baselines

The two scored neural submissions are included under `submitted/` so the
repository contains the code that was sent for hidden scoring. They remain
Apache-2.0. See `submitted/NOTICE.md`.

- Dual-pass method: [luxluxshan/arc2-nvarc-v1](https://www.kaggle.com/code/luxluxshan/arc2-nvarc-v1)
- Grids15 solver: [junaid512/arc-agi-31-11](https://www.kaggle.com/code/junaid512/arc-agi-31-11)
- Weights used by both, not included here: [sorokin/qwen3_4b_grids15_sft139](https://www.kaggle.com/models/sorokin/qwen3_4b_grids15_sft139)
- Inspected and not submitted: [yusuketogashi/arc-baseline-rebuild](https://www.kaggle.com/code/yusuketogashi/arc-baseline-rebuild)

Other local copies of public notebooks are not part of this tree.
