# ARC-AGI-2 project state

This is the handoff ledger for a fresh session. Git in this repository is the source of truth. Kaggle is execution evidence. Do not treat chat text as a newer authority than the commits and hashes below.

## Current position

- Project: ARC Prize 2026 / ARC-AGI-2
- Repository: `mlhzer/arc-prize-2026-arc-agi-2`
- Phase: Phase 3, Candidate A infrastructure. This ledger does not make Candidate A a replacement for the Phase 1 model-free baseline. See "Open strategy decision".
- Current gate: Candidate A loads and generates in qualification kernel version 3, classified `PASS_WITH_KNOWN_METADATA_DISCREPANCY`. A five-task exposed probe parsed every grid and matched 2 exactly. Neither result is a competition score. The sealed-confirmation set stays closed. Stage A’s strict verifier still rejects this model mount. Details are on branch `candidate-a-stage-a-qualification`.

## Candidate A

- Model: Qwen2.5-Coder-14B-Instruct-AWQ
- Artifact ID: `qwen2.5-coder-14b-instruct-awq-eb3172f06a6d6b3a15f08947b0668d782e4d2d2c`
- Frozen manifest SHA-256: `a0d6f8ee6eb0daf3666ff0174afe000651dc1597b0307394bfb12e8f13dcac73`
- Profile ID: `candidate-a-stage-a-greedy-v1`
- Profile SHA-256: `0f508204937b6bac35c81f418475a8957c8aa210ce095ca723414db5e4e16e12`
- Recorded model mount: `/kaggle/input/models/qwen-lm/qwen2.5-coder/transformers/14b-instruct-awq/1`

## Recorded runtime context

These values are recorded context. They do not all come from one retained output. The archived notebook's Kaggle metadata block says `accelerator` `none` and `isGpuEnabled` false, while cell 46's saved output records four NVIDIA L4 GPUs. That metadata inconsistency is unresolved.

Saved output of `research/kaggle/candidate-a-qualification/candidate-a-qualification-pre-gptqmodel.ipynb` includes Python 3.13.15, PyTorch `2.11.0+cu128`, CUDA runtime 12.8, Transformers 5.16.1, and four NVIDIA L4 GPUs with capability pair `[8, 9]`.

`docs/research/provenance/phase3-candidate-a-awq-gptqmodel-dependency.md` records Accelerate 1.14.0 in a later package inventory. That version is not in the retained failure-notebook output.

The qualification and runtime notes also name the executable `/usr/bin/python3`. In the failure notebook that path appears in failed subprocess traces, not in the runtime version printout.

## Qualification result

The downloaded notebook is archived in the private evidence repository at `notebooks/arc-prize-2026-arc-agi-2-solver.ipynb`, SHA-256 `8f4af87682f943df572d98a2d6f82e497f23bb52ff320074668db4f44d97b57b`, commit `426ec5ed123d5e7b6e6a33bbc43dd309f0faaf2d`. A downloaded notebook does not identify a Kaggle saved version or session. No saved-version ID or session ID is in the file.

Cell 46, execution count 16, is a manual smoke test. Its source sets `prompt = "Solve this ARC task:"` and generates with `max_new_tokens=8`, `do_sample=False`, `num_beams=1`, and `use_cache=True`. Its saved output records `MODEL LOAD: PASS`, load time 184.15 seconds, `GENERATION: PASS`, and generation time 2.62 seconds. The generated text begins `Solve this ARC task: Given a string of lowercase letters, find`. That prompt belongs to cell 46. The canonical diagnostic still defines `TINY_USER_PROMPT = "Reply with the single word pong."` and `MAX_NEW_TOKENS = 8`.

Cell 47, execution count 17, executes `/kaggle/working/candidate_a_environment_qualification.py` after checking that the file is 40,191 bytes. Its saved output records `PASS_WITH_KNOWN_METADATA_DISCREPANCY`, `Diagnostic exited with code: 0`, and output sizes 16,263, 952, and 10,415 bytes. Those three files are not in the archive, and their hashes are not recorded.

Cell 21, at 2026-10-08T13:50:43Z, records the working diagnostic as 40,191 bytes and SHA-256 `5e1553f6449c45a1ef0b11654db5b46f1bdb84750a55f463fb27ee6324259219`. Cell 47 ran about 58 minutes later and checked size only. This ledger does not treat that hash as verified at the moment cell 47 ran.

| Output | Cell 47 reported size | Retained failure notebook |
| --- | --- | --- |
| `candidate_a_environment_qualification.json` | 16,263 bytes | 15,898 bytes |
| `candidate_a_environment_qualification.md` | 952 bytes | 859 bytes |
| `candidate_a_runtime_metadata_observation.json` | 10,415 bytes | 10,415 bytes |

The shared 10,415-byte observation size does not establish that the failure run and cell 47 are the same run. The JSON and Markdown sizes differ. The historical failure notebook remains `FAIL`, exit code 1.

## What is proven

- The retained pre-GPTQModel notebook records `Classification: FAIL` and `Diagnostic exited with code: 1`, with the failure output sizes in the table above.
- The canonical diagnostic source defines `TINY_USER_PROMPT = "Reply with the single word pong."`
- The six offline artifacts below match the listed SHA-256 values.
- The installer at commit `0896b41f07eb5731fd2c9e9ecc0ff2dea1fd7464` verifies transport hashes, materializes canonical filenames, and installs offline.
- Archived notebook cell 46 records the smoke-test load and generation, including the prompt `Solve this ARC task:` and the times 184.15 and 2.62 seconds.
- Archived notebook cell 47 records `PASS_WITH_KNOWN_METADATA_DISCREPANCY`, exit code 0, and the three reported output sizes.

## What is not proven

- A Kaggle saved-version ID or session ID for the archived notebook
- That the diagnostic SHA-256 was checked again when cell 47 ran
- That the three cell 47 output files have been archived or hashed
- That the patched `gptqmodel/utils/hub.py` bytes are preserved
- That the notebook metadata accelerator setting and the cell 46 GPU output describe one verified runtime
- That the sentence from cell 46 came from the canonical diagnostic
- That the shared 10,415-byte observation size identifies the failure run and cell 47 as one run
- Stage-A benchmark success
- A benchmark score
- A competition result

## Historical failures to keep

- The original qualification `FAIL` stays a failure. The dependency note is `docs/research/provenance/phase3-candidate-a-awq-gptqmodel-dependency.md`. The retained notebook is `research/kaggle/candidate-a-qualification/candidate-a-qualification-pre-gptqmodel.ipynb`, 76,829 bytes, SHA-256 `392db642012c9ba8225365e328c8f4f0adce19d6a77b4556c0616e8b990c7d65`. Its saved output says exit code 1.
- An earlier Stage-A attempt failed because the frozen-identity verifier did not uniquely match the mounted Candidate A. That attempt is not a successful benchmark. Do not weaken the verifier to absorb it.
- The known metadata discrepancy stays:

| File | Frozen SHA-256 | Previously observed Kaggle SHA-256 |
| --- | --- | --- |
| `config.json` | `af62852325fc708a05ee3fba8b7b0c53d352e2689870bff176098347fefa8ad0` | `0c174aa8d52f5dec4e2e0d4b3ec4b1ff261d16bb80b58f03c1c06528e6ed6640` |
| `generation_config.json` | `ecb757011810ba01e0b9987c652f44108d10c2b13b791a035cca84d3537148b8` | `49472ee80149a1724e9e655debb3daa22115f42ee947507434e6ddd6fd9be100` |
| `tokenizer_config.json` | `959e7f1d9a1b7641a6d6ce05ca97b75c7894fcb66cbe5a040406458fb1128ee4` | `5b5d4f65d0acd3b2d56a35b56d374a36cbc1c8fa5cf3f3febbbfabf22f359583` |

## Kaggle dataset IDs

The authoritative point-in-time owned listing is the private evidence file `candidate-a-kaggle-dataset-identity.md` in `mlhzer/arc-prize-2026-arc-agi-2-evidence`, commit `ca776f8eb59974ef0638587e10396c9b72fa36fb`, SHA-256 `fa90be279548a81fbbbbd6f8f53eecf36350bd0f13dd52bdcc565df55b0a747c`.

That listing confirmed these three IDs, each `ready` at version 1:

- `mlhzer/arc-agi-2-candidate-a-stage-a-execution-bundle`
- `mlhzer/arc-agi-2-candidate-a-runtime-scripts`
- `mlhzer/arc-candidate-a-offline-dependencies`

These other IDs appear in local metadata or historical notes. The same evidence record reports them absent from that owned listing, with `datasets status` returning 403 Forbidden:

- `mlhzer/arc-agi-2-candidate-a-gptqmodel-deps`
- `mlhzer/arc-agi-2-candidate-a-gptqmodel-deps2`
- `mlhzer/arc-candidate-a-runtime-scripts`
- `mlhzer/arc-cli-create-test-2026`
- `mlhzer/arc-agi-2-stage-a-source-bundle-5893488`

`mlhzer/arc-candidate-a-runtime-scripts` is not interchangeable with `mlhzer/arc-agi-2-candidate-a-runtime-scripts`. The `5893488` ID remains the historical source-bundle name in the publication note. It is not the execution payload.

An absent owned-listing entry or HTTP 403 does not establish deletion, renaming, or nonexistence. Any future dataset publication needs a separate review of the intended slug, dataset metadata, publication result, and version. Do not rename these datasets in an unrelated edit. Canonicalization is its own later checkpoint.

## Compatibility patch

Original `gptqmodel/utils/hub.py` from the verified wheel, SHA-256 `bd02396b9624edbb14217ede4a2de2fc9a79b89c4c649d84634474cfde5f521c`.

The archived notebook cell 41 records a string replacement in `gptqmodel/utils/hub.py`. Its saved output prints the original file as SHA-256 `bd02396b9624edbb14217ede4a2de2fc9a79b89c4c649d84634474cfde5f521c` and the patched file as SHA-256 `dac77da9a199f5b09ed35f400c50dc0ff03fd2259e4df9b43b00e086a85406eb`. The patched bytes are not in the archive, so that hash is still not recomputed from a retained file.

No patch file is in this repository. Do not invent one.

## Verified dependency hashes

| File | SHA-256 |
| --- | --- |
| `gptqmodel-6.0.3+cu128torch2.11-cp313-cp313-linux_x86_64.whl` | `cd52616d03a3cc83cb5cf3e081ee958598493195240c853ec428b60debed1d23` |
| `logbar-0.4.14.tar.gz` | `4ab9ad3896a297562937187204f5a84e81b869039848dd5ea19b1ad966fdf3fc` |
| `tokenicer-0.0.14.tar.gz` | `ef4d8346e1cc747f2c7854eb6510b6fe95d09941ed33b4a89ea1f1bbb7b849d0` |
| `device_smi-0.5.7.tar.gz` | `0e46ce3379e5e879d6a04b9266b9896cbbbfae3d62b22bba2ae2c9299b5a6469` |
| `defuser-0.0.28.tar.gz` | `e8cd3805dc9189a0ea8151b17eea9b8bc2223861b26687f85da7ed00803b7c40` |
| `pypcre-0.6.2.tar.gz` | `c6925d4a0af2fa27a24656bf02cac4d75e0a00fdf2c70a1b8d4cc99c32d0c57c` |

The wheel is 161,484,095 bytes. Kaggle transport filename: `gptqmodel-6.0.3cu128torch2.11-cp313-cp313-linux_x86_64.offline`.

Earlier checkpoint-preparation instructions contained two transcription errors. Those strings are not artifact hashes. Use the table above.

## Authoritative files

- Diagnostic: `kaggle/diagnostics/candidate_a_environment_qualification.py`
- Diagnostic SHA-256: `5e1553f6449c45a1ef0b11654db5b46f1bdb84750a55f463fb27ee6324259219`
- Diagnostic size: 40,191 bytes
- Diagnostic commit: `827dd11c012e744f3a4756768a1ec12c2b538ae4`
- Installer: `kaggle/install_candidate_a_gptqmodel_offline.py`
- Installer SHA-256: `44ed4619e9a2347d04f387efe7f40ab858eae225e571a25c4191e803f3d72b7e`
- Installer commit: `0896b41f07eb5731fd2c9e9ecc0ff2dea1fd7464`
- Pre-installation investigation: `docs/research/provenance/phase3-candidate-a-awq-gptqmodel-dependency.md` at `d3ed9df9baff7a39a5ae35faf18835e5fdab13e0`
- Qualification record: `docs/research/provenance/phase3-candidate-a-qualification.md`
- Compatibility record: `docs/research/provenance/phase3-candidate-a-compatibility-patch.md`
- Runtime record: `docs/research/provenance/phase3-candidate-a-kaggle-runtime.md`
- Publication record: `docs/research/provenance/phase3-candidate-a-kaggle-publication.md`

The untracked notebook `research/kaggle/candidate-a-qualification/candidate-a-qualification-pre-gptqmodel.ipynb` is the retained historical failure, exit code 1. Do not delete it, stage it, or treat it as the reported pass.

Private evidence records, not edited by this ledger:

- `candidate-a-kaggle-dataset-identity.md`, commit `ca776f8eb59974ef0638587e10396c9b72fa36fb`
- `candidate-a-qualification-evidence-summary.md`, commit `d9ce49485502e7cc55154ce2d894b2ec87d5a584`, SHA-256 `19665aba39809774093f0339685fb64e0ad1cd288daa5b57fd99f621fabf73a3`
- `notebooks/arc-prize-2026-arc-agi-2-solver.ipynb`, commit `426ec5ed123d5e7b6e6a33bbc43dd309f0faaf2d`, SHA-256 `8f4af87682f943df572d98a2d6f82e497f23bb52ff320074668db4f44d97b57b`

## Freeze rules

- Do not modify the canonical diagnostic, the installer, the Stage-A runner, or the Stage-A verifier as part of ordinary documentation work.
- Do not edit model weights, model metadata, or model configuration to clear the known discrepancy.
- Do not commit the six dependency binaries.
- Do not rename the Kaggle datasets above until the canonicalization checkpoint.
- Do not create a Phase 3 result tag from this qualification.
- Do not start Stage A from this ledger alone.

## Open strategy decision

`docs/contracts/phase1-contracts.md` defines a model-free baseline. Tags `phase1-baseline` and `phase2-transform-search`, and the records under `evidence/runs/`, are that baseline work. `ARC-AGI2-Execution-Strategy.md` still describes Phase 1 as the model-free milestone whose directories are created when implementation starts. That strategy sentence is older than the implementation. Candidate A is environment and infrastructure evidence for one model.

No current document decides whether Candidate A replaces the model-free baseline, follows it, or stays beside it. Resolving that decision needs an explicit record that states the role of the Phase 1 and Phase 2 results, the role of Candidate A, and the experiment that would connect model output to the Proposal contract. This ledger does not make that decision.

## Solver position

Phase 1 is implemented on this branch. Tag `phase1-baseline` points at `c542258f98874a581c61c6610cab5a6b25b4542a`. `src/arc_solver/submission.py` validates `submission.json`, `src/arc_solver/scoring.py` scores exact pass@2, and `src/arc_solver/phase1_run.py` writes a submission and then scores labeled attempts. The recorded development result is `evidence/runs/phase1-baseline-identity-rotate180-v1`, 0/44.

Phase 2 exact-fit search is recorded under tag `phase2-transform-search`. `docs/exposure-ledger.md` records decision 2/164 versus baseline 0/164, then one sealed confirmation at 0/157 versus 0/157. That confirmation set is no longer sealed and is not available for reuse.

The bounded-translation extension is a separate development run:

- Preregistration: `a109b9ad07b77604dd289f33858ce8a245a8797f`
- Implementation: `d2083e55e99cab646bfdefdb52ac6c7962c7e181`
- Evidence: `19e5f3f614e8456d6aad98c942b93c33dfafe8c2`
- Same 755 development outputs: baseline 2/755, Phase 2 v1 9/755, translation v2 12/755
- Three new solves over v1, no regressions, runtime 25.37 seconds
- The preregistered development criterion was met. This is not a generalization claim.

The colour-specific shift, v3, did not beat that result. Evidence commit `44e15861d9b590d3bf422774d167f701aea5b0cf` records v3 at 11/755, with 111 tasks stopped by the 10,000-node cap. The singleton-restricted follow-up, v4, is a separate development run:

- Preregistration: `863b4210e11ef2a3af2dde9700192d1b2e4642e3`
- Implementation: `176f356e356a99b3a85767aca969e2206104e8bd`
- Same 755 outputs: baseline 2/755, v1 9/755, v2 12/755, v3 11/755, v4 9/755
- The preregistered rule required v4 strictly above 12/755. It was not met.
- 38 tasks exhausted the same 10,000-node cap, and none of those 38 had found a hypothesis before stopping. 655 tasks completed with no fit. 10 completed with a fit.

The repeated local-neighbourhood rule, v5, is a separate development run and did not beat translation v2:

- Preregistration: `69b0f051b1a0d33c185e9c255158bb68b25496e1`
- Implementation: `d6784c7fd79fbf0a99aa484234eab9c7dcf1c2a1`
- Evidence: `evidence/runs/phase2-repeated-local-rule-development-v1`
- Same 755 outputs: baseline 2/755, v1 9/755, v2 12/755, v3 11/755, v4 9/755, v5 5/755
- The preregistered rule required v5 strictly above 12/755. It was not met.
- Against v5: baseline gained 3 with 0 regressions; v1 lost 4; v2 lost 7; v3 gained 1 and lost 7; v4 lost 4.
- 489 tasks were dimension-compatible under D4. 477 of those had no v2 exact training fit, and 1 of those 477 had a v5 exact training fit. 6 tasks completed with a v5 fit and 697 completed with none. The eight-geometry enumeration finished; it was not stopped by a budget.
- Runtime 72.58 seconds. Metrics SHA-256 `4d9722ddc5a1ad93ab7a0b5862acf83762ea75582b0e7247b9cdfc25672f6809`.

The compositional grid programs, v6, are a separate development run. The grammar was frozen from the coverage audit before this score:

- Preregistration: `ec7b7e2b700347a7bac9feb097449acca6da0a72`
- Scored implementation: `1fec87cb9b54f6aa472ada5f56db58ce9e8d2135`
- Evidence: `evidence/runs/phase2-compositional-grid-programs-development-v1`
- Same 755 outputs: baseline 2/755, v1 9/755, v2 12/755, v3 11/755, v4 9/755, v6 14/755
- The preregistered rule required v6 strictly above 12/755. It was met. This is not a generalization claim.
- Against v6: baseline gained 12 with 0 regressions; v1 gained 9 and lost 4; v2 gained 9 and lost 7; v3 gained 10 and lost 7; v4 gained 9 and lost 4.
- Enumeration matched the audit: 372,392 programs executed, 0 tasks stopped by the 756 cap, 14 exact training fits, 9 nontrivial fits outside v2. All 9 of those tasks had their one development test output correct. `1cf80156` is one of the nine and remains exposed.
- Runtime 193.14 seconds. Metrics SHA-256 `fd30f4b5416e0bcd007ddf86f8a836689283e524afcd0bc295170ecb400dde82`.

Candidate A qualification does not replace that model-free baseline and does not authorize Stage A.

## Next action

Do not reopen `phase2-sealed-confirmation-v1`. Do not add operators or widen the v6 grammar after seeing 14/755. Do not weaken the Stage A verifier to accept the known metadata mismatch. The next model step is a preregistered prompt protocol on branch `candidate-a-stage-a-qualification`, not another ad hoc Kaggle run.

## Timeline

1. `827dd11c012e744f3a4756768a1ec12c2b538ae4` added the canonical qualification diagnostic.
2. The diagnostic failed on the missing GPTQModel import.
3. `d3ed9df9baff7a39a5ae35faf18835e5fdab13e0` recorded the dependency investigation. Installation was still pending.
4. `362d82c5d0c04265847e9658f38f89eae3128c00` added the offline installer.
5. `0896b41f07eb5731fd2c9e9ecc0ff2dea1fd7464` finalized Kaggle transport filenames in that installer.
6. A later result was reported as `PASS_WITH_KNOWN_METADATA_DISCREPANCY`, exit code 0.
7. Evidence commit `426ec5ed123d5e7b6e6a33bbc43dd309f0faaf2d` archives the downloaded notebook. Cell 46 holds the smoke-test prompt and generation. Cell 47 holds the diagnostic classification and reported sizes. Stage A remains unrun.
