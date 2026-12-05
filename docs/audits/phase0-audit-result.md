The local rules evidence is empty, while the overview is only a partial snapshot. I will therefore treat live-source verification as necessary rather than using the saved material as authoritative for current constraints. The data package itself is structurally valid, but its 240-task “test” file is an exact prefix copy of training data, so it is placeholder evidence only.

Phase 0 completed strictly read-only. No project files, Git state, packages, environment, or model weights were modified; no third-party code or model inference was executed. Final Git status remained clean.

Evidence was checked on 2026-10-04. Gate labels below mean:

- `PRE-P1`: mandatory correction before the first Phase-1 implementation commit.
- `LATER`: mandatory before the relevant later phase.
- `OPTIONAL`: useful but not required.

## 1. Verified competition constraints

- **CONFIRMED FACT:** ARC-AGI-2 is the static-grid track, not an interactive environment. Current authority: [ARC Prize ARC-AGI-2](https://arcprize.org/competitions/2026/arc-agi-2). The interactive wording in `Overview/Overview.txt` belongs to ARC-AGI-3-style evaluation and is stale/misplaced.
  - Risk: designing an interactive agent or citing the local overview description would be wrong.
  - Action: correct the saved constraints summary.
  - Gate: `PRE-P1`.

- **CONFIRMED FACT:** Submissions are Kaggle notebooks producing `submission.json`; direct prediction upload is not the competition mechanism. CPU and GPU notebook runtime are each at most 12 hours, with internet disabled. Sources: [Kaggle competition](https://www.kaggle.com/competitions/arc-prize-2026-arc-agi-2) and [Kaggle code-competition documentation](https://www.kaggle.com/docs/competitions).

- **CONFIRMED FACT:** For every test input, exactly two grids are required: `attempt_1` and `attempt_2`. A test output earns one if either grid exactly equals ground truth, otherwise zero. The competition score averages this binary result over task test outputs, not whole tasks. Multi-output tasks therefore contribute multiple scoring units.

- **CONFIRMED FACT:** `submission.json` is keyed by task ID; each value is an ordered list corresponding to the task’s test inputs. Each element contains exactly `attempt_1` and `attempt_2`.

- **CONFIRMED FACT:** The live leaderboard uses approximately 50% of hidden test data; the remainder determines final standings. Current sources describe 120 semi-private and 120 private tasks: [ARC-AGI-2 dataset structure](https://arcprize.org/arc-agi/2) and [Kaggle leaderboard](https://www.kaggle.com/competitions/arc-prize-2026-arc-agi-2/leaderboard).

- **CONFIRMED FACT:** Public files contain placeholders; Kaggle code-competition evaluation runs the notebook against hidden data. The precise hidden mount/replacement path is not documented in the inspected material and remains **UNKNOWN / REQUIRES TESTING** in a Kaggle rerun.

- **CONFIRMED FACT:** L4x4 is currently advertised for the competition with 96 GB aggregate GPU memory. Sessions must have internet disabled, are competition-restricted, and consume quota at twice the older T4x2/P100 rate. A single-GPU fit must still be measured; aggregate L4x4 memory is not evidence that Candidate A fits one device.

- **CONFIRMED FACT:** Competition-specific limits are one submission per day, two final submissions, and at most five team members. Source: [Kaggle rules](https://www.kaggle.com/competitions/arc-prize-2026-arc-agi-2/rules).

- **CONFIRMED FACT:** Current dates:
  - Start: 2026-03-25.
  - Entry/team-merger deadline: 2026-10-26.
  - Final competition submission: 2026-11-02.
  - Paper deadline: 2026-11-08.
  - Results: 2026-12-04.
  - Sources: Kaggle overview and [ARC Prize 2026](https://arcprize.org/competitions/2026).

- **CONFIRMED FACT:** Public external data and pretrained models are permitted subject to accessibility, cost, licensing, and winner obligations. Final inference cannot depend on hosted APIs because internet is disabled. The external-resource language in the binding rules is broader than the local overview’s “freely and publicly available” summary.

- **CONFIRMED FACT:** Kaggle rules identify competition-data access as Apache-2.0, but also prohibit redistribution to people who have not accepted the rules. Keeping the data out of Git is appropriate.

- **UNKNOWN / REQUIRES CLARIFICATION:** Official prize and licensing pages conflict:
  - Kaggle rules say “Innovation Prize,” a top-five 85% bonus split, and CC-BY-4.0 winner licensing.
  - Current ARC Prize pages say “Grand Prize,” first eligible private-set 85% solution, and authored code/methods under CC0 or MIT-0.
  - `Overview/Overview.txt` mixes “Grand Prize” with the top-five bonus scheme.
  - Action: seek written host clarification; use the stricter reproducible/open-source posture meanwhile.
  - Gate: `LATER`, before public release, model eligibility claims, or prize reliance.

- **CONFIRMED FACT:** The Paper Prize is separate from the ARC-AGI-2 Solution Writeup prize. A paper must link to a working Kaggle submission; it need not have a high score. The official paper guidance says not to report training-set performance. Source: [Paper Prize](https://arcprize.org/competitions/2026/paper).

## 2. Workspace/resource inventory

- **LOCAL-FILE OBSERVATION:** Tracked baseline consists of exactly ten allowlisted files: the three canonical documents, two Python utilities, `START-HERE.md`, three repository-hygiene files, and `BOOTSTRAP-SHA256.json`.

- **LOCAL-FILE OBSERVATION:** Ignored resources:
  - `Rules/Rules.txt`: empty, 0 bytes, SHA-256 `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`.
  - `Overview/Overview.txt`: 7,832 bytes, SHA-256 `07c4fa34eb51e7dc...224a605db3e392`; partial Kaggle copy with no capture timestamp/version.
  - `Data/...`: exact six-file package; fully validated in section 21.
  - `Leaderboard/...zip`: 72,415 bytes, SHA-256 `bf8640025283d331...71dd37ca6043b4`; public snapshot dated 2026-09-29.
  - `Codes/`: seven quarantined artifacts, audited in section 3.
  - `Models/qwen2.5_14b_4bit/`: Candidate A metadata and weights, audited in section 4.
  - `.venv/`: CPython 3.12.10 environment.

- **LOCAL-FILE OBSERVATION:** The leaderboard ZIP contains one CSV, SHA-256 `4f341075868fa645...d5eb1effbb78fa3`, with 2,240 ranked teams plus a rank-zero sample row. It contains no model, method, submission, or private-score evidence.

- **LOCAL-FILE OBSERVATION:** The saved leaderboard’s top row was 83.06, while current indexed Kaggle content shows materially different ranks/scores. No method conclusion may be drawn from either snapshot; this likely reflects staleness or rescoring but the cause is **UNKNOWN / REQUIRES TESTING**.

## 3. Reference-solution comparison

All `Codes/` material is quarantined evidence and must not be copied wholesale.

1. `arc-agi-2-copyable-program-search-atlas.ipynb`
   - SHA-256 `5f031be9cf0c7ffa...7d98c786f8c91a`.
   - CPU-only D4 transformations plus globally consistent color remapping, exact demonstration verification, then simple fallbacks.
   - Stored result: 9/1,076 public-training outputs, pass@2 0.84%; applicable-program coverage 0.65%.
   - Claims Apache-2.0 for original code, but no complete license/NOTICE accompanies it.
   - Clean-room value: transparent exact-fit baseline, explicit coverage, generation/evaluation separation.
   - Weakness: extremely narrow hypothesis space.

2. `twin-lb33-verbatim.ipynb`
   - SHA-256 `ba07febad7b69dc...2408db3ea1e34b`.
   - Qwen3-4B grid-specific checkpoint; per-task LoRA test-time training; D4 and color augmentation; grammar-constrained DFS; frequency/NLL ranking; intended four-L4 execution.
   - Stored evidence: 2.5/4 debug tasks, not a full evaluation.
   - No source revision, checkpoint-training provenance, or notebook license.

3. `33-89-sota-arc-agi2-minimal-perfpatch-solver.ipynb`
   - SHA-256 `7fa0507d005c897e...e7884a5e05936d`.
   - Same NVARC lineage.
   - Title claims 33.89%; stored final selector scores 2.5/4, while a nonfinal selector scores 3/4.
   - The headline score is not independently reproducible from the artifact.

4. `arc-agi-2-nvarc-plus.ipynb`
   - SHA-256 `5a11774118db4e06...b0739b5868399b`.
   - Adds selector diversity and an exact-input retrieval overlay.
   - Stored overlay fails with `NameError`, but its intended behavior maps known public inputs to stored solutions. It is contamination-sensitive and must not be repaired or reused.
   - Stored run generated only one key; full-validator raw score was 0.5 task-equivalent.

5. `fork-of-nvarc-plus-adaptive.ipynb`
   - SHA-256 `1f6854ebf8ba094a...56b568010b2e0aa`.
   - Combines NVARC with CPU DSL, MCTS-like search, heuristic “GRPO,” archive transfer labelled “JEPA,” and a separate prompted Qwen route.
   - Stored evidence: CPU prepass 0/120, no MCTS hits, Qwen phase skipped, 2.5/4 debug score, and 167/172 identity fallbacks.
   - “GRPO” and “JEPA” terminology overstates what is implemented.
   - No component demonstrates an incremental held-out gain.

6. `arc-agi-2-program-synthesis-dihedral-group-nca.ipynb`
   - SHA-256 `6e94f0e9578fab14...815dbb4348a30ed8`.
   - Symbolic DSL, D4 TTA, intended decision tree and per-task NCA.
   - Stored evaluation: 0/172.
   - Static defects include a missing decision-tree import, incompatible rectangular-grid augmentations, swallowed errors, and “MDL” that is only insertion order.
   - Not a performance baseline; some high-level DSL organization may be reimplemented independently.

7. `arc_agi2_model_mount_probe.py`
   - SHA-256 `955cd6d707efc3e8...6260e7dfd4ce1`.
   - Environment probe only; no solver, score, provenance, or license.

Shared useful ideas suitable only for clean-room reimplementation:
- Exact demonstration verification.
- Invertible D4/color augmentation.
- Per-task adaptation-state reset.
- Constrained output syntax.
- Candidate deduplication.
- Cheap-first scheduling and explicit deadlines.
- Consensus/self-score features, subject to held-out validation.

Shared risks:
- Opaque ARC-specific checkpoints and unknown training exposure.
- Four-task debug subsets used as evidence.
- Unsafe `pickle.load` shard ingestion.
- Time-dependent DFS coverage.
- Unlicensed notebook code.
- Evaluation labels loaded in the same notebook process.
- Unsupported leaderboard and “SOTA” claims.

Exposure ledger seed:
- Explicit target grids: `00576224`, `0d3d703e`.
- Other public task IDs embedded or specially handled: `007bbfb7`, `00d62c1b`, `0c786b71`, `0ca9ddb6`, `1cf80156`, `1e0a9b12`, `12997ef3`, `070dd51e`, `08ed6ac7`.
- Evaluation debug IDs: `0934a4d8`, `36a08778`, `981571dc`, `aa4ec2a5`.
- Official-paper examples additionally expose `e3721c99`, `898e7135`, `cbebaa4b`, and `b5ca7ac4`.
- Action: record these before defining any “sealed” split.
- Gate: `PRE-P1`.

## 4. Local environment and Candidate A

- **CONFIRMED FACT:** The repository-local interpreter for this audit was CPython 3.12.10.
- **LOCAL-FILE OBSERVATION:** Selected installed-package metadata shows only `pip 25.0.1`; Torch, Transformers, Accelerate, tokenizers, safetensors, AutoAWQ, bitsandbytes, vLLM, NumPy, pytest, Ruff, and mypy are absent.
- **CONSEQUENCE:** This environment is suitable for standard-library Phase-1 work but provides no local evidence about model loading or GPU compatibility.

Candidate A:

- **LOCAL-FILE OBSERVATION:** 29 files including Hugging Face cache metadata; 13 root model artifacts.
- Total package: 9,991,789,884 bytes.
- Weight shards: 9,980,170,584 bytes across three safetensors files.
- Model: `qwen2`, `Qwen2ForCausalLM`, 48 layers, 14.77B logical parameters.
- Quantization declaration: AWQ, 4-bit, group size 128, zero point, GEMM layout.
- Active context limit: 32,768. The model-card 131,072-token claim requires absent YaRN configuration.
- Tokenizer files and chat template are internally consistent.
- No `.py`, `auto_map`, custom-code requirement, unsafe weight format, symlink, or absolute model path was found.
- Index and safetensors headers agree on 1,251 tensors and three shards; offsets/shapes/dtypes were structurally coherent without loading tensors.
- Cached revision: `eb3172f06a6d6b3a15f08947b0668d782e4d2d2c`.
- **CONFIRMED FACT:** That revision exists in the upstream [Qwen Hugging Face repository](https://huggingface.co/Qwen/Qwen2.5-Coder-14B-Instruct-AWQ/tree/eb3172f06a6d6b3a15f08947b0668d782e4d2d2c), whose artifact listing and sizes align with the local package.
- **CONFIRMED FACT:** Upstream and local material declare Apache-2.0.

- **LOCAL-FILE OBSERVATION:** The user-supplied full-content fingerprint is `39ade7f6b32ad5519f20d86526f3f307ccd951d27430f9b93c2ec87554e688ea`.
  - It was not recomputed in this audit.
  - It is evidence for the verifier’s selected fingerprint payload, not independently proven whole-directory identity.

- **UNKNOWN / REQUIRES TESTING:** Kaggle loading, AWQ backend availability, one-L4 fit, throughput, deterministic output, ARC utility, and legal eligibility.
  - The Apache license is favorable, but current OSAID/model-weight wording conflicts with the pretrained-model carve-out.
  - Action: obtain host clarification and perform Stage A on Kaggle.
  - Gate: `LATER`.

## 5. Errors, risks, drift, and unnecessary overhead

1. Authority drift
   - Evidence: competition facts are repeated in all three documents; some are stale or contradictory.
   - Risk: silent policy divergence.
   - Action: one dated constraints ledger with URLs, hashes, conflicts, and verification status; other documents link to it.
   - Gate: `PRE-P1`.

2. Evaluation terminology
   - Evidence: “holdout,” “selection/checkpoint,” “sealed checkpoint,” “public evaluation,” and “Kaggle public” are used inconsistently.
   - Risk: repeatedly inspected tasks can be presented as untouched.
   - Action: adopt the taxonomy in section 8 and explicit exposure transitions.
   - Gate: `PRE-P1`.

3. Phase-1 scope inflation
   - Evidence: `ARC-AGI2-Execution-Strategy.md` proposes loader, scorer, submission writer, candidate lineage, splits, manifests, DSL-oriented types, and broad repository structure at once.
   - Risk: delayed empirical baseline and unnecessary abstractions.
   - Action: use the smaller milestone in section 15.
   - Gate: `PRE-P1`.

4. Candidate contract is conceptual
   - Evidence: no exact canonical serialization, hash domain, test-output identity, failure semantics, or budget units.
   - Risk: incompatible records and irreproducible deduplication.
   - Action: approve a minimal versioned schema before implementation.
   - Gate: `PRE-P1`.

5. Profiles are called immutable but contain mutable reverse links
   - Evidence: measured results and experiment IDs are profile fields.
   - Risk: every run changes profile identity.
   - Action: separate artifact manifest, immutable inference profile, runtime binding, and run manifests.
   - Gate: `PRE-P1` for schema; implementation later.

6. Run evidence is ignored
   - Evidence: `.gitignore` excludes all `experiments/runs/` and `*.log`.
   - Risk: claim-bearing manifests disappear or lack an immutable store.
   - Action: track compact evidence records and ignore only large/raw artifacts.
   - Gate: `PRE-P1`.

7. Canonical utility locations conflict
   - Evidence: bootstrap files and examples use root scripts; the proposed tree moves them to `scripts/` and `benchmarks/`.
   - Risk: stale commands and manifest entries for no functional gain.
   - Action: keep stable root entry points for now.
   - Gate: `PRE-P1`.

8. Package verifier false-success conditions
   - Correct behavior: nonempty explicit model-type, architecture, or quantization mismatches produce FAIL and exit 1.
   - Defects: expectations are optional; tokenizer validation is filename-only; safetensors descriptors/offsets are not fully checked; index tensor names are not matched to headers; duplicate JSON keys are accepted; source revision is only asserted; remote-code detection is incomplete; symlinks/extra unsafe files are not inventoried; and structural failures may produce no JSON.
   - “Full-content” omits accepted `tokenizer.model`/`spiece.model` and arbitrary package files.
   - `--json-output` can overwrite a model input.
   - Action: harden before using it as an evidence gate and rename weaker fingerprints accurately.
   - Gate: `LATER`, before model/package acceptance. The documentation downgrade is `PRE-P1`.

9. GPU benchmark false-success conditions
   - Correct behavior: declared quantization mismatch, detected CPU/disk/meta offload, non-CUDA parameters in single placement, and differing measured token IDs fail. Per-run hashes are retained, and throughput is correctly labelled as including prefill.
   - Defects: profile ID is not enforced; weights/package fingerprint are not bound; `measure-runs=1` vacuously passes determinism; exact GPU index/buffers/offload hooks are not fully checked; generated search settings are not fully pinned; one tokenizer EOS overrides multi-EOS model defaults; PyTorch allocator memory undercounts process VRAM; early exceptions/interruption can leave no current machine record or stale PASS; and HF offline flags are not network isolation when custom code is allowed.
   - Action: harden before first GPU use.
   - Gate: `LATER`.

10. Overhead to avoid
   - Do not build a universal loader, complete semantic event graph, object subsystem, DSL, model adapters, router, or three-tier document bureaucracy in Phase 1.
   - Do not preserve routine chats or every rejected generation.
   - Do not maintain mutable reverse indexes from profiles to experiments.
   - Gate: `OPTIONAL simplification`.

## 6. Recommended architecture and candidate contract

Use four small concepts rather than one overloaded universal candidate:

- `Task`: validated train pairs plus ordered test inputs.
- `Proposal`: immutable generator output, discriminated as `program_ir`, `structured_hypothesis`, or `direct_grid`.
- `CandidatePrediction`: one valid grid for one `(task_id, test_index)`, derived from a proposal or fallback.
- `CandidateEvaluation`: separate verification/ranking record; never mutate the proposal.

Minimum proposal fields:

- `schema_version`
- `candidate_id`
- task ID and optional test index
- candidate kind
- canonical payload or artifact reference and SHA-256
- generator/config ID
- model and prompt profile IDs when applicable
- parent candidate/event IDs
- seed, round, and explicit budget
- representation/IR version
- exposure/provenance flags

Required semantics:

- Canonical JSON hashing with domain/schema version.
- Explicit statuses: success, invalid syntax, invalid grid, timeout, budget exhausted, backend failure.
- Executable hypotheses are tested on every demonstration through a restricted interpreter.
- Direct-grid candidates are valid first-class candidates; they cannot truthfully claim demonstration consistency unless generated by a task-level process also evaluated leave-one-demo-out.
- Exact demo fit is a filter/feature, not evidence of test generalization.
- No unrestricted generated Python.

Do not implement `semantic_id` until a real deduplication case requires it. A protocol/function plus frozen records is sufficient before a second backend exists.

## 7. Recommended repository tree

Keep the utilities at their current stable root names. Add only:

- `src/arc_solver/`
  - `types.py`
  - `io.py`
  - `scoring.py`
  - `submission.py`
  - `baseline.py`
- `tests/`
  - synthetic fixtures and focused tests
- `configs/`
  - split/task-list and baseline configuration
- `docs/audits/`
- `docs/sources/`
  - authoritative-source/hash ledger
- `docs/exposure-ledger.md`
- `experiments/definitions/`
- `evidence/runs/`
  - tracked compact manifests/metrics/artifact indexes
- `local-artifacts/`
  - ignored raw predictions, logs, model outputs
- `pyproject.toml`, `README.md`, `THIRD_PARTY.md`, project license

Defer model adapters, restricted IR/interpreter packages, object extraction, Kaggle wrappers, and decision-record directories until their first use.

## 8. Evaluation protocol and contamination safeguards

Evidence classes:

1. Development folds: iterative work on versioned training-task folds.
2. Decision set: fixed disjoint task list opened only at scheduled architecture/model decisions.
3. Sealed local confirmation: hash-committed task list, used only for preregistered batches. “Sealed” is procedural, not equivalent to hidden Kaggle data.
4. Official public evaluation: 120 calibrated public tasks, used sparsely as a public benchmark, not as the daily loop.
5. Kaggle semi-private/public leaderboard: sparse hidden evidence; never a model-shopping oracle.
6. Final private: final ranking evidence only.

Once any set is inspected, record the exposure and never call it untouched again.

Metrics:

- Primary: exact success per test output under two attempts.
- Secondary: whole-task success, task-clustered confidence intervals, runtime/output, memory, coverage, failure categories.
- Candidate diagnostics: parse rate, executable rate, demo-fit rate, distinct valid grids/hypotheses at fixed K, oracle success at fixed K, unique solves over baseline.
- Pixel accuracy only as a diagnostic.
- Bootstrap/statistical resampling must cluster by task because outputs from one task are correlated.

Contamination controls:

- Version and hash every ordered task list.
- Record source, task ID, exposure type, date, and whether a target was seen.
- Exclude explicitly target-exposed IDs from sealed claims.
- Treat public-eval performance of inherited reference ideas as prior exposure, even if exact target grids were not copied.
- Do not use the placeholder test set as held-out evidence; it is duplicated training data.

## 9. Local ↔ NVIDIA ↔ Kaggle plan

The local repository remains authoritative for source, tests, data validation, deterministic search, scoring, submission formatting, manifests, and Git.

Supported Kaggle workflow:

1. Build a thin notebook/script bundle from a clean commit.
2. Use `kernel-metadata.json` with competition/model sources, internet disabled, private notebook, and the intended machine shape.
3. Push with the supported Kaggle CLI.
4. Poll notebook status.
5. Download output/log artifacts.
6. Verify result hashes locally.
7. Commit only compact evidence manifests; keep raw artifacts ignored.

Relevant supported commands are `kaggle kernels push`, `kaggle kernels status`, and `kaggle kernels output`; official metadata supports competition, dataset, model, and notebook sources.

Use ordinary clean “Save & Run All” notebook executions for infrastructure tests. Do not consume a scored submission for a hardware smoke test.

External NVIDIA becomes worthwhile only when repeated GPU experiments make Kaggle queue/quota/round-trip latency the bottleneck. Prefer the same GPU family and identical artifact/profile/procedure hashes. External results accelerate iteration; Kaggle remains authoritative.

## 10. Model compatibility and selection plan

Separate identities:

- Artifact manifest: source repository, immutable revision, all load-bearing file hashes, license.
- Inference profile: artifact ID, adapter/loader, tokenizer/rendering hash, generation settings, quantization, dtype, context, trust policy.
- Runtime binding: logical resource ID to host-specific path.
- Run manifest: environment and result; profiles do not point back to runs.

Candidate A Stage A status:

- Source/package structure: supported by local and upstream metadata.
- License: Apache-2.0 confirmed.
- Offline package completeness: statically plausible.
- Exact Kaggle runtime, AWQ backend, one-L4 fit, speed, and eligibility: unresolved.
- ARC contribution: completely untested.

Stage B requires:

- Frozen prompts/parser.
- Same candidate/token/time budget, or explicit normalization.
- Main decision metric: incremental exact-match contribution over the deterministic baseline.
- Demo consistency retained only as a diagnostic.
- Candidate oracle reported only as an upper bound.
- Small shortlist and recorded rejection reasons.
- No ensemble/router without a frozen-data ablation including runtime.

## 11. Git baseline hygiene and post-audit plan

Identity:

- HEAD: `b83c3b5f44dfc1a2b755ae1fb2188945c5e0bbbd`
- Branch: `main`
- Upstream: `origin/main`, cached divergence `+0/-0`
- `phase0-input`: annotated tag pointing exactly to HEAD
- Commit count: one; HEAD has no parent
- Status: clean before and after audit
- Remote: `https://github.com/mlhzer/arc-prize-2026-arc-agi-2.git`
- Commit/tag email: GitHub no-reply address
- Anonymous GitHub access returned 404, consistent with private or unavailable; exact GitHub visibility setting could not be authenticated and remains unknown.

Bootstrap SHA-256 values all match current working-tree bytes:

- `.editorconfig`: `95b1096e45498ea2315d17b06345ffa5452fdb6eed320aaa339c2d6fbca909cc`
- `.gitattributes`: `15c86a4ce3ccff5ed8a285122b7356d8f26b9e9640f05ecaf749e8669a68d2ea`
- `.gitignore`: `e4ad5848cdf40d24d079320f8e4a385d602ef56d0fa885aa6619bb78c8546e98`
- Execution strategy: `e6e705c39b727d1cae5a7bc8ffa4a81c493511c456506628ea7f0701faa4cead`
- Model protocol: `93bac95f296f9fe92f489d5ae7930a823d931e0a89db664eade097c7e42062ab`
- Audit specification: `37a0bf8dd7ee2145051878555d864715de64a159f5ef272e2760f1bea7dffefd`
- `START-HERE.md`: `e8e043bb69ac199d592ba45627467fd1c3ed4716ed85a3ecc023a8d2aa358212`
- GPU benchmark: `88888ae8d23165a2a1911b6a025d2c72eb838fa1dbb7bb1952ce8c365ed8fb19`
- Package verifier: `decabfacea3f74108cea16c36e6a753b04738de339353b210de1b405a5a1d945`
- Manifest itself: `6a6cebe86bd6274f1be17f3592e505699932eb47d7b6540337f310b0f2a3db39`

Ignore behavior correctly covers local resource directories, environments, weights, archives, Kaggle credentials, conventional submissions, caches, and logs. Gaps include `token.txt`, generic credential JSON, and untracked `results/`; more importantly, finalized run evidence is currently ignored.

Post-approval commit sequence:

1. Preserve this audit report unchanged.
2. Commit authoritative constraints, source ledger, exposure ledger, terminology, license decision, and Phase-1 boundary corrections.
3. Commit repository-hygiene/evidence-retention corrections.
4. Harden utilities in isolated commits before their first evidentiary use.
5. Begin the model-free Phase-1 implementation.
6. Never rewrite the root commit or move the `phase0-input` tag.

## 12. Three falsifiable first research experiments

1. Small exact-fit transform search
   - Hypothesis: clean-room D4 plus consistent color remapping improves held-out pass@2 over identity/rotation fallback.
   - Baseline: identity and 180° rotation.
   - Intervention: enumerate D4 and globally consistent color maps, retaining only exact demo fits.
   - Metric: held-out exact output pass@2, coverage, oracle-at-K, runtime.
   - Failure: no positive decision-set gain or failure to reproduce the sign on sealed confirmation.

2. Object representation
   - Hypothesis: typed connected-component features add unique solves over an equal-budget raw-grid transform search.
   - Baseline: raw-grid primitives only.
   - Intervention: canonical objects plus a minimal set of object selection/movement/copy operations.
   - Metric: unique held-out solves, candidate-oracle delta, demo-fit/test-fit gap, CPU seconds.
   - Failure: no confirmed unique solves or runtime/overfitting cost exceeds gain.

3. Structured counterexample-guided repair
   - Hypothesis: typed mismatch feedback improves repair success over generic retry under matched candidate/time/token budgets.
   - Baseline: generic retry or blind local mutation.
   - Intervention: verifier-derived shape, color-count, object-correspondence, and cell-difference feedback.
   - Metric: repaired candidates that both fit demos and solve held-out outputs, end-to-end pass@2, compute per added solve.
   - Failure: no replicated gain over generic retry.

## 13. Exact first Kaggle GPU infrastructure benchmark

Prerequisites: approved hardened verifier/benchmark, exact Candidate A profile, internet disabled, and a clean notebook version.

Procedure:

1. Attach Candidate A and expose only one L4 to the benchmark process.
2. Recompute and compare the full package fingerprint against `39ade7f6...e688ea`.
3. Require model type `qwen2`, architecture `Qwen2ForCausalLM`, AWQ 4-bit metadata, revision `eb3172...d2c`, and no remote code.
4. Run single placement with one warm-up, three measured greedy repetitions, and 120 maximum new tokens.
5. Write machine-readable verifier and benchmark records to `/kaggle/working`.
6. Retrieve them through Kaggle tooling and validate hashes locally.

Equivalent current CLI shape, after correcting the scripts:

```bash
CUDA_VISIBLE_DEVICES=0 python hf_causal_lm_gpu_benchmark.py \
  --model-dir /kaggle/input/<candidate-a-resource> \
  --profile-id qwen2.5-coder-14b-instruct-awq-eb3172f \
  --expected-quantization awq \
  --placement single \
  --warmup-runs 1 \
  --measure-runs 3 \
  --max-new-tokens 120 \
  --json-output /kaggle/working/candidate-a-single-l4.json
```

PASS requires exit zero plus a current matching JSON record, exact package/profile identity, NVIDIA CUDA, all parameters and persistent buffers on one GPU, no offload hooks, successful generation, three identical token hashes, and recorded load/generation memory and timings.

This proves only package/runtime compatibility for that micro-workload. It does not prove representative context capacity, full-run runtime, or ARC ability.

## 14. CPU/local versus GPU-dependent

CPU/local:

- JSON/schema/grid validation.
- Scoring and submission validation.
- Splits and exposure ledger.
- Representations, deterministic transforms, IR/interpreter.
- Search, verification, ranking, pair selection.
- Candidate lineage and manifests.
- Recorded-output replay.
- Static package/provenance checks.
- Unit/integration tests.

GPU-dependent:

- Model loading and effective quantization.
- Prompt/program generation.
- Test-time adaptation or fine-tuning.
- Model tournament.
- Throughput, batching, KV-cache, and multi-GPU tests.

Kaggle-authoritative:

- Exact dependency availability.
- L4 placement and memory.
- Offline behavior.
- Hidden-data rerun behavior.
- Complete 12-hour execution and valid scored submission.

## 15. Exact smallest Phase-1 milestone

A reproducible model-free end-to-end baseline:

1. Validate challenge and solution JSON into typed immutable structures.
2. Implement official output-level pass@2 scoring.
3. Implement `submission.json` writer and strict validator.
4. Implement identity plus one distinct deterministic fallback.
5. Add minimal immutable candidate/evaluation records.
6. Add synthetic tests and optional local integration against ignored official data.
7. Execute one frozen development run and emit a complete manifest/metrics record.

Exit criterion: one clean local command loads a configured split, produces two valid attempts for every output, scores available labels exactly, and records reproducible evidence.

Explicitly excluded: object extraction, DSL expansion, model adapters, GPU code, repair, routing, ensembling, Kaggle deployment, and paper work.

## 16. Result-provenance manifest

Required fields:

- schema, run, and experiment IDs
- status and failure category
- start/end UTC
- parent/baseline run IDs
- Git commit, dirty flag, and code-bundle hash
- hypothesis, baseline, intervention
- config ID/path/hash
- data-package ID and six file hashes
- split ID, ordered task-list hash/count
- exposure-ledger version/hash
- solver/representation/IR/metric versions
- model/artifact/prompt profile IDs when applicable
- seeds and determinism policy
- candidate/token/time/adaptation budgets
- environment ID, Python/packages, OS/hardware/CUDA
- metric definitions, denominators, aggregates
- artifact logical paths, sizes, hashes
- completion/failure information

Layout:

- `experiments/definitions/<experiment-id>.yaml`
- `evidence/runs/<run-id>/manifest.json`
- `evidence/runs/<run-id>/metrics.json`
- `evidence/runs/<run-id>/artifact-index.json`
- ignored `local-artifacts/<run-id>/...`

Records become append-only once cited. Corrections create a superseding run, not an overwritten result. Hidden competition outputs stay out of Git; only their private artifact hashes and access-controlled locations are recorded.

## 17. Candidate-lineage design

For every candidate entering ranking, and all selected predictions, retain:

- candidate/event ID
- task and test-output identity
- canonical payload/grid hash
- source type and generator/config/profile/prompt IDs
- parent candidate/event IDs
- operation producing the child
- seed and budget consumed
- demo-verification result
- counterexample ID and typed mismatch summary
- repair operation
- ranking-feature version and values
- individual rank/score
- pair-selection decision ID
- selected attempt slot
- final submission artifact hash

Aggregate discarded parse/invalid counts; do not retain every token trace or failed generation.

## 18. Attempt-pair selection and ablation

For two distinct candidate grids, correctness events are mutually exclusive because a test output has one exact ground truth. If candidate probabilities were perfectly calibrated, selecting the two highest probabilities would already maximize coverage. Diversity is useful only because estimated probabilities are imperfect and candidate errors/families are correlated.

Recommended strategy:

- Deduplicate exact grids first.
- Put the highest individual-probability candidate in `attempt_1`.
- Choose `attempt_2` by estimated residual success conditioned on the first being wrong, with simple family/source/shape diversity features.
- Attempt order has no effect on score; it is diagnostic only.

Smallest valid ablation:

- Freeze candidate pools and individual ranker.
- Compare naive top-2, simple family-diverse top-2, and learned pair scoring.
- Use identical candidates and zero additional generation.
- Evaluate official per-output pass@2, changed-pair outcomes, oracle gap, and task-clustered uncertainty.
- Retain pair selection only if the gain appears on the decision set and has the same sign on sealed confirmation.

## 19. Document and Git change control

Authority hierarchy:

1. Phase-0 specification for audit scope.
2. Dated official-constraints/source ledger.
3. Approved Phase-0 report and decisions.
4. Machine-readable contracts/configurations.
5. Model-selection protocol.
6. Execution strategy as a roadmap/hypothesis.
7. `START-HERE.md` as navigation only.
8. Utilities as implementations, never policy authorities.
9. Bootstrap manifest as integrity metadata only.

Keep canonical active names stable. Use Git history and milestone tags rather than `v2`, dates, or `FINAL` copies.

Preserve:

- this material audit report
- approved architecture decisions
- solver/model prompts affecting behavior
- experiment definitions and claim-bearing outputs
- material AI-assisted designs or analyses tied to claims

Do not preserve routine debugging chat, raw transcript archives, or duplicated summaries already represented by a diff and run manifest.

## 20. Minimal CPU CI and clean-room checklist

CPU CI after Phase 1:

- Python 3.12.
- No GPU, model weights, secrets, or competition data.
- Import/compile checks.
- Synthetic challenge/schema/grid validation.
- Score denominator and pass@2 tests.
- Multi-test ordering tests.
- Submission completeness and fallback tests.
- Candidate canonicalization/hash tests.
- Deterministic replay test.
- Manifest schema validation.

Clean-room release:

1. Clone exact commit/tag.
2. Verify source hashes and clean status.
3. Create a fresh environment from pinned dependencies.
4. Run all model-independent tests.
5. Verify data and model manifests separately.
6. Start a fresh Kaggle session with only documented resources.
7. Disable internet and run top-to-bottom.
8. Confirm no offload, missing dependency, hidden absolute path, or secret.
9. Validate every task/output and exactly two attempts.
10. Confirm runtime safety margin and artifact hashes.
11. Record environment, commands, result, and provenance.
12. Verify project and third-party license obligations.

## 21. Exact six-file data-package validation

All six files are strict UTF-8 JSON objects with no BOM, duplicate keys, parse errors, or nonstandard constants.

Hashes and sizes:

- `arc-agi_training_challenges.json`: 4,010,050 bytes; `779eaba89790ebad9af02514a7efc0aefaf2cf8236f046a31bbf8b9ec48f20f5`
- `arc-agi_training_solutions.json`: 658,743 bytes; `9f07a38bd25af5e83aa5bf85c5cb1a1fefdb30f6a755256fa65429e697ca97f9`
- `arc-agi_evaluation_challenges.json`: 984,679 bytes; `e7c62a4bd211867c6b538f66b8013b81f299663c82ca062f49a52bf439d6e4e8`
- `arc-agi_evaluation_solutions.json`: 223,838 bytes; `84be4f4f39b79e82c36d565fc878830988b094917f052ee7069aef30b33ca8f1`
- `arc-agi_test_challenges.json`: 1,015,295 bytes; `232264c58f825ee77327dcfc9f4e5cb2f83b8d997eb69032be1bf2205bbe1a83`
- `sample_submission.json`: 19,936 bytes; `6b372dce41ad86a941ccdcbebb2b1926fd4f011d77c824ff421d77730f169a9a`

Counts:

- Training: 1,000 tasks, 3,232 demonstration pairs, 1,076 test inputs/solution outputs, 69 multi-test tasks.
- Evaluation: 120 tasks, 358 demonstrations, 172 test inputs/solution outputs, 49 multi-test tasks.
- Test placeholder: 240 tasks, 767 demonstrations, 259 test inputs, 17 multi-test tasks.

Alignment:

- Training challenge and solution key sets and order are exactly equal.
- Evaluation challenge and solution key sets and order are exactly equal.
- Every solution-list length equals its task’s test-input count.
- Challenge test entries contain only `input`; no output leakage.
- IDs are lowercase eight-character hexadecimal strings.
- Training and evaluation IDs are disjoint.
- Evaluation and test IDs are disjoint.

Grid validation:

- 11,987 grids inspected.
- Every grid is nonempty, rectangular, 1–30 rows and columns.
- Every cell is an integer but not a boolean, in 0–9.
- Zero structural, type, range, or dimensional anomalies.

Placeholder behavior:

- All 240 test IDs equal the first 240 ordered training IDs.
- Every test task is value-identical to its matching training task.
- Range: `00576224` through `42918530`; next training ID is `42a15761`.
- There are 240 duplicated tasks and 1,026 duplicated whole examples.
- This is conclusively placeholder data, not held-out evidence.

`sample_submission.json`:

- Exactly 240 top-level keys, matching test challenge keys and order.
- Exactly 259 list elements, one per test input and in order.
- Every element has exactly `attempt_1` and `attempt_2`.
- Every attempt is `[[0,0],[0,0]]`.
- All attempt pairs are equal; none equals the corresponding test input or known matching training solution.
- It demonstrates schema only, not a meaningful baseline.

The package has no embedded acquisition manifest, Kaggle version ID, or signed official checksum. Its official origin is therefore based on local placement/user context rather than cryptographic source binding. Add a tracked source/hash ledger before Phase 1.

## 22. `phase0-input` baseline verdict

**RECOMMENDATION: YES — retain it permanently as the project’s root commit.**

Reasons:

- It is a one-commit, no-parent root.
- HEAD, annotated `phase0-input`, and cached `origin/main` all point to the same commit.
- Working tree and index are clean.
- Tracked files exactly match the bootstrap allowlist.
- Every bootstrap SHA-256 entry matches.
- No data, models, reference notebooks, environment, secrets, submissions, or large artifacts are tracked.
- No developer username appears in tracked paths.
- Commit and tag use a no-reply email.
- The remote URL contains no embedded credential.
- The tracked baseline is safe even if later made public.

Caveats do not invalidate the root: several documents and utilities contain hypotheses or defects, but this commit is explicitly the immutable pre-audit input. Rewriting it would reduce auditability.

## 23. Required corrections before Phase 1

Mandatory before the first implementation commit:

1. Preserve the approved audit report and record resulting decisions.
2. Create one dated authoritative competition/source ledger, retaining unresolved official conflicts.
3. Correct static-versus-interactive wording and distinguish Solution Writeup from Paper Prize.
4. Mark both strategy documents explicitly non-authoritative and conditional on approved audit findings.
5. Normalize evaluation terminology and exposure transitions.
6. Add the official-data acquisition/hash manifest and task-exposure ledger.
7. Adopt a project license and third-party policy compatible with the strictest current official wording; record unresolved host questions.
8. Approve the minimal task, candidate, scoring, submission, and run-record contracts.
9. Narrow Phase 1 to section 15.
10. Resolve evidence retention versus `.gitignore`; add an ignored raw-artifact location and tracked compact records.
11. Keep canonical utilities at root and correct the ambient-`python` example to an explicit project interpreter for local use.
12. Define `BOOTSTRAP-SHA256.json` hash-domain/regeneration semantics and update it after approved canonical-file corrections.
13. Downgrade documentation claims that the current verifier is a strict package gate or that the current benchmark is decision-grade.

Mandatory later:

- Harden `verify_hf_model_package.py` before trusting package PASS/fingerprints.
- Harden `hf_causal_lm_gpu_benchmark.py` before any GPU evidence.
- Obtain written clarification of model/weight eligibility and prize/license conflicts.
- Perform Candidate A’s Kaggle Stage A.
- Freeze exact model-tournament metrics and budgets before Stage B.
- Establish full offline rerun and clean-room evidence before submission.

Optional improvements:

- Broader secret-ignore patterns or secret scanning.
- ADRs after the first genuinely consequential decision.
- Full object/DSL hierarchy.
- External NVIDIA resources.
- Additional model families, routers, or ensembles.
- Continuous GPU power/utilization telemetry.
- A large generalized event graph or universal loader.

Phase 0 stops here. Awaiting approval.
