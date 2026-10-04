# ARC-AGI-2 Engineering & Research Strategy

## 1. Core decision

The currently opened repository root is `WORKSPACE_ROOT`.

Local Windows + Cursor + the private Git repository are the development source of truth.
Project code and documentation must not depend on a developer-specific absolute path.
Use project-relative paths from `WORKSPACE_ROOT`; external runtimes such as Kaggle may
record their own absolute mount paths only as runtime provenance.

Do not run large CUDA-oriented checkpoints on Intel Iris Xe. Build and test all model-independent ARC machinery locally. Execute model inference only in an NVIDIA environment.

Use Kaggle ARC L4 as the first authoritative GPU environment. Add external NVIDIA compute only when iteration throughput becomes a real bottleneck.

The system is **model-agnostic at its contract boundary, not at every implementation detail**.

## 2. Environment roles

### Local Windows / Cursor
- repository and Git
- ARC I/O and schema validation
- representations / object extraction
- deterministic transforms
- constrained DSL / normalized candidate IR
- search
- verifier
- structured counterexamples
- repair logic
- ranking / attempt diversity
- evaluator / splits
- submission writer
- tests / recorded model-output fixtures
- experiment ledger / documentation
- immutable machine-readable run manifests for claim-bearing results

The ARC core should run without Torch/Transformers.

### NVIDIA development — optional
Use only when repeated model experiments justify it:
- hypothesis/program generation
- prompt/representation experiments
- model tournament
- adaptation/fine-tuning if experimentally justified
- batching/throughput sweeps

Provider-specific APIs must not leak into ARC core logic.

### Kaggle ARC L4 — authoritative
- checkpoint/quantization/package compatibility
- exact model load / VRAM / throughput
- single-GPU fit
- batching / multi-GPU strategy
- offline dependency availability
- full end-to-end runtime
- final notebook rerun/submission behavior

## 3. Stable solver boundary

The ARC core talks to a narrow interface:

    HypothesisGenerator.generate(task_context, budget) -> CandidateBatch

Model-specific behavior sits behind:

    ModelAdapter(profile).generate(...) -> raw generations -> normalized CandidateBatch

Local backends:
- DeterministicGenerator
- RecordedFixtureGenerator
- explicit failure/mock backends

NVIDIA backends:
- HFCausalLMAdapter for ordinary offline decoder-only causal LMs
- additional family-specific adapters only when a materially different model earns evaluation

The ARC core never needs to know whether a candidate came from Qwen, another LM, or deterministic search.

## 4. Normalized candidate contract

Every generator should eventually emit the same immutable proposal envelope, conceptually:

    CandidateProposal
      candidate_id
      semantic_id
      task_id / test_scope
      kind: program_ir | direct_grid
      normalized payload + payload hash
      source/generator/profile/prompt IDs
      representation_version
      parent/source-event IDs
      seed/budget/round
      provenance/exposure metadata

Evaluation is stored separately from the immutable proposal. A repair creates a child
proposal; it never mutates its parent.

`program_ir` candidates execute only through the restricted interpreter. `direct_grid`
candidates are allowed when a generator legitimately proposes a final grid directly.
Never execute unrestricted model-generated Python.

This boundary is central to:
- model swapping
- deterministic replay
- model-output caching
- local downstream testing
- ensemble/router ablations
- paper reproducibility

## 5. Model profiles

Each candidate model gets an immutable profile containing:

- profile ID
- exact checkpoint/source/revision or artifact fingerprint
- license/provenance
- model family / architecture
- adapter/loader family
- tokenizer/chat template
- quantization/dtype
- trust_remote_code requirement
- context limits
- generation/stop settings
- package requirements
- local/Kaggle resource path mapping
- measured infrastructure results
- experiment IDs using this profile

Do not build a universal loader for unrelated model types. Start with the HF causal-LM envelope and expand only when justified.

## 6. Model selection

Qwen2.5-Coder-14B-Instruct-AWQ is Candidate A, not the assumed winner.

Use a two-stage tournament described in `ARC-AGI2-Model-Selection-Protocol.md`.

Key principle: select on reproducible held-out ARC contribution under comparable compute, not model size, reputation, or a single development result.

A router or ensemble is accepted only if an ablation shows its held-out gain justifies runtime and complexity.

## 7. Research hypothesis

Current hypothesis:

    task
    -> raw + structural/object representation
    -> deterministic search and/or model proposals
    -> normalized candidate IR
    -> DSL/AST validation
    -> restricted execution
    -> exact verification on all demonstrations
    -> structured counterexample
    -> targeted repair/search
    -> ranking + diversity
    -> attempt_1 + attempt_2

This is a hypothesis, not doctrine.

The strongest research candidate is structured counterexample-guided program refinement: convert verification failures into precise structural evidence and test whether that improves repair quality over generic retry/reflection under matched compute.

## 8. Candidate lineage and evidence graph

For important experiments, every candidate that can influence a final prediction should
be traceable through its derivation chain.

A candidate record should eventually be able to identify, where applicable:

- candidate ID and parent candidate ID(s)
- task/test-output identity
- source type: deterministic search, model proposal, repair, mutation, ensemble, or fallback
- model profile ID and prompt/rendering profile ID when model-generated
- representation version and candidate-IR/program hash
- generation/search budget consumed
- exact demonstration-verification result
- structured failure/counterexample ID
- repair/refinement operation
- ranking features / score
- runtime cost
- whether it was selected as attempt_1 or attempt_2

Do not store huge reasoning transcripts merely for appearance. Preserve the structured
lineage needed to reproduce, debug, or support a claim.

The intended evidence graph is:

    final prediction
      <- selected candidate
      <- ranking / pair-selection decision
      <- verification / counterexample
      <- repair or original proposal
      <- deterministic source or model profile
      <- task representation / configuration
      <- experiment run

This lineage is especially important if structured counterexample-guided refinement
becomes a claimed contribution.

## 9. Evaluation discipline

Maintain separate evidence classes:

1. exploratory development folds
2. a versioned selection/checkpoint set consulted only at planned decision points
3. a sealed local checkpoint set opened only for preregistered experiment batches
4. public ARC evaluation / Kaggle public evidence used sparingly as external milestones
5. final/private evidence

Do not keep calling a repeatedly inspected set "untouched". Once opened, record the
exposure and either treat it as a selection set or create a new sealed checkpoint set.
Exact split ratios and task counts belong in versioned configs and must be justified by
measurement; they are not architectural constants.

Primary competition metric: official exact-match per test output.

Diagnostics:
- whole-task success
- pixel accuracy only where useful
- solver coverage
- candidate parse/execution/verification rates
- failure taxonomy
- runtime/task
- memory
- model throughput
- GPU-seconds per solved output

Maintain a reference-exposure ledger for public task IDs/outputs embedded or specifically handled by third-party material.

Every important change:

    hypothesis
    -> baseline
    -> intervention
    -> controlled experiment
    -> metric
    -> result
    -> conclusion


## 10. Two-attempt selection objective

Subject to Phase-0 verification of the official scoring rule, treat the two allowed
predictions as a **pair-selection** problem rather than automatically returning the two
highest individually ranked candidates.

Conceptually:

- `attempt_1`: maximize estimated correctness;
- `attempt_2`: maximize marginal coverage conditional on `attempt_1` being wrong.

Candidate diversity may include different transformation families, object interpretations,
output shapes, representations, search/model sources, or verified ambiguity classes.

Evaluate at least:

- naive top-2 ranking;
- a simple diversity-aware heuristic;
- an evidence-based marginal-coverage selector if justified by data.

Keep this component only if frozen held-out evaluation shows a real gain under the
competition metric and runtime budget.

## 11. Result provenance contract

Any result used to compare systems, justify an architectural decision, support a
leaderboard claim, or appear in the final writeup must be traceable to an immutable
run record.

At minimum, a meaningful run manifest should identify:

- run ID and experiment ID
- parent/baseline run ID where applicable
- UTC timestamp
- Git commit and whether the working tree was dirty
- hypothesis / intervention being tested
- exact configuration ID or configuration hash
- model profile ID(s) and checkpoint/artifact fingerprint(s)
- dataset version, split ID, and the evaluated task IDs or a deterministic task-list hash
- representation / DSL / solver version where relevant
- random seed(s)
- runtime environment ID, package versions, hardware, CUDA/driver details where relevant
- compute budget / candidate budget / refinement budget
- primary and diagnostic metrics
- completion status and failure category
- paths and hashes for result artifacts needed to reproduce or audit the claim

Recommended later run layout:

    experiments/runs/<run_id>/
      manifest.json
      metrics.json
      artifacts/
      logs/

Run artifacts should be append-only/immutable once a result is cited. Human-readable
summary tables may be regenerated from manifests, but they must not become the only
record of the experiment.

Git documents software evolution. The experiment manifests document scientific evidence.
Do not use Git commit messages as a substitute for experiment records.


## 12. Change control, AI-assistance provenance, and technical decisions

Keep active canonical filenames stable. **Git commits/tags are the authoritative version
history**; do not create `v1`, `v2`, `FINAL2`, or date-suffixed copies in the active tree.

For the clean restart, initialize Git *before* the authoritative Phase-0 audit and commit
the exact audit inputs as a clean `phase0-input` baseline. Phase 0 itself is read-only:
Cursor may inspect Git state but must not stage, commit, tag, push, pull, fetch, switch
branches, change remotes, or edit files.

After the audit is reviewed:

1. preserve the returned audit verbatim in a separate commit;
2. tag the reviewed audit milestone if useful;
3. apply approved audit-driven changes in later commits with concise rationale;
4. use milestone tags/releases for important states rather than duplicate files.

Preserve AI assistance selectively:

- always version solver/model prompts that affect competition behavior;
- preserve major AI-assisted audits, experiment designs, or architecture decisions when
  they materially influence a scientific claim;
- do not archive routine debugging/chat noise when the Git diff already captures the work.

For major architectural choices, use lightweight decision records with:

    context
    decision
    alternatives considered
    evidence
    consequences
    status

The objective is transparent provenance, not a transcript archive.

## 13. Repository growth policy

Do not create the final directory tree up front. Start with the smallest structure that
the next falsifiable milestone requires and grow it only when evidence creates a real
need.

Expected Phase-1 shape after Phase-0 approval:

    <repo-root>/
    ├─ src/arc_solver/
    │  ├─ types.py
    │  ├─ io.py
    │  ├─ candidates.py
    │  ├─ metrics.py
    │  └─ solve.py
    ├─ tests/
    ├─ configs/
    ├─ docs/audits/
    ├─ experiments/runs/
    ├─ scripts/
    │  └─ verify_hf_model_package.py
    ├─ benchmarks/
    │  └─ hf_causal_lm_gpu_benchmark.py
    ├─ Data/                         # local, ignored
    ├─ Models/                       # local, ignored
    ├─ Codes/                        # quarantined reference material, ignored
    ├─ Rules/ Overview/ Leaderboard/ # local reference snapshots, ignored initially
    ├─ README.md
    ├─ EXPERIMENTS.md
    ├─ THIRD_PARTY.md
    ├─ pyproject.toml
    ├─ .gitignore
    ├─ .gitattributes
    └─ .editorconfig

Add object extraction, restricted IR/interpreter, model adapters, Kaggle wrappers,
decision records, CI, and additional subpackages only when their phase begins.

## 14. Phase gates

### Phase 0 — authoritative audit
Run only from a clean committed `phase0-input` state. Read-only. Verify competition facts,
actual official JSON/schema/sample-submission files, reference implementations, licenses,
model artifacts, environment assumptions, Git hygiene, model-selection protocol,
evaluation methodology, canonical scripts, and architecture. Re-derive conclusions from
evidence; do not inherit conclusions merely because an earlier exploratory audit found them.

### Phase 1 — reproducible model-free baseline
Apply only approved Phase-0 corrections, then implement loader, scorer, submission
validator, deterministic fallback, immutable candidate/evaluation records, minimal
candidate-lineage primitives, leakage-resistant versioned splits, provenance ledger,
tests, and experiment manifest. Git already exists from the clean pre-audit baseline.

Exit criterion: complete reproducible local evaluation with no model dependency.

### Phase 2 — first authoritative GPU benchmark
Attach Candidate A to Kaggle, internet off, run `hf_causal_lm_gpu_benchmark.py`.
Test single-GPU placement first.

Record:
- exact checkpoint/artifact identity
- Python/PyTorch/Transformers/CUDA
- load success/time
- VRAM
- CPU/disk offload
- generation latency/throughput
- deterministic reruns

This is infrastructure validation, not a scored submission and not ARC-quality evidence.

### Phase 3 — model tournament
Shortlist only serious eligible candidates.

Stage A: infrastructure/legal compatibility.
Stage B: fixed ARC capability benchmark under matched/normalized compute.

Do not repeatedly expand the candidate list based on development-set noise.

### Phase 4 — verified hybrid baseline
Integrate the selected model backend(s) with constrained candidate IR, exact verification, ranking, and deterministic fallback.

Ablate deterministic-only vs model-only vs hybrid.

### Phase 5 — research contribution
Test structured counterexample-guided repair against:
- one-shot generation
- verifier-only retry
- generic self-reflection
- structured error feedback

Use matched compute and frozen tasks.

### Phase 6 — runtime / multi-GPU
Only after algorithmic value:
- adaptive budgets
- batching
- task-level parallelism
- candidate diversity
- fallback guarantees
- multi-GPU scheduling
- global deadline with safety margin

### Phase 7 — submission hardening
Full offline rerun.
Validate:
- every required task/test output
- exactly two attempts
- schema
- fallbacks
- dependency availability
- provenance
- runtime safety
- reproducibility

## 15. Scored-submission discipline

Do not use the daily scored submission as a hardware smoke test.

Use ordinary Kaggle notebook runs for infrastructure/integration.

Submit for scoring only after a successful complete offline rerun that writes a valid `submission.json` for every required output.

Public leaderboard feedback is sparse external evidence, not the development loop.

## 16. External GPU priority

1. Kaggle L4 first — actual target environment.
2. External single L4 if repeated GPU iteration becomes a bottleneck.
3. Other compatible NVIDIA compute for batch experiments if useful.

Do not architect around a cloud vendor.

## 17. CPU CI and clean-room reproducibility

After Phase 1 has real model-independent tests, add a small CPU-only CI workflow for
loader/schema, candidate IR, DSL/transforms, verifier, ranking/pair-selection, and
recorded-model-output integration tests. Do not make CI depend on a GPU, secret model
weights, or competition data committed to Git.

Before a final submission/release, perform clean-room reproduction:

1. **fresh local CPU environment** — install from documented dependencies and run the
   model-independent test suite;
2. **fresh Kaggle session** — attach only documented resources, keep internet disabled,
   run the documented entry point from start to finish, and confirm a complete valid
   submission artifact within the runtime budget.

Record the clean-room environment, commands, result, and artifact hashes. Near release,
summarize this in `REPRODUCIBILITY.md`.

## 18. What the final repository should demonstrate

- clean separation of our code, official material, and third-party references
- exact provenance
- explicit model-selection rationale
- baseline before complexity
- frozen evaluation splits and contamination safeguards
- falsifiable experiments and ablations
- negative results preserved
- no leaderboard-only tuning
- swappable model backend
- deterministic replay via recorded model outputs
- candidate lineage from proposal/repair to final attempt
- pair-aware selection of attempt_1 / attempt_2 when evidence supports it
- selective, transparent provenance for material AI-assisted decisions
- CPU CI for model-independent code
- clean-room local and Kaggle reproduction before final release
- reliable offline fallbacks
- runtime decisions backed by measurements
- thin Kaggle wrapper around tested core code
- complete explanation of why each retained component exists

The objective is not a repository that looks impressive. It is a repository whose claims are easy to audit and reproduce.
