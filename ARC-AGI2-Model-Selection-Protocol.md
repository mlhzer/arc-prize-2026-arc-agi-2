# ARC-AGI-2 Model Selection Protocol

## 1. Principle

The solver is model-agnostic at its **contract boundary**, not at every implementation detail.

Different model families legitimately differ in tokenization, chat templates, quantization, context behavior, loading, stop conditions, and runtime.

Stable architecture:

    ARC core
      -> HypothesisGenerator
          -> ModelAdapter
              -> ModelProfile
                  -> checkpoint/artifact

Replacing Candidate A with Candidate B must not require changes to ARC core logic.

## 2. Controlled compatibility envelope

Start with offline/local text causal LMs suitable for explicit ARC hypothesis/program generation and loadable in the target NVIDIA/Kaggle environment.

Do not build a magical universal loader.

Add a new adapter only when a materially different model family has a serious evidence-based reason to enter the tournament.

## 3. Model profile

Each candidate profile records:

- immutable profile ID
- exact checkpoint/source/revision
- artifact/config fingerprint
- license/provenance
- model family / architecture
- loader/adapter family
- tokenizer/chat-template behavior
- prompt/rendering profile ID and prompt/template fingerprint
- normalized candidate-output schema / IR version
- quantization/dtype
- trust_remote_code requirement
- context limit
- generation defaults
- stop-token behavior
- package requirements
- local/Kaggle path mapping
- infrastructure benchmark result ID
- experiments using this exact profile

Changing an inference-relevant field creates a new profile version.

## 4. Candidate shortlist

Use a small, deliberately diverse shortlist.

Candidates should enter because they offer a plausible advantage in at least one dimension:
- ARC-specific adaptation
- program/code synthesis quality
- reasoning quality
- speed
- VRAM efficiency
- hypothesis diversity
- complementary failure modes

Do not endlessly add models because a development score plateaued.

Record why each candidate was admitted.

## 5. Stage A — infrastructure and eligibility screen

A candidate survives only if:

1. competition/license compatibility is verified;
2. the complete artifact can run offline;
3. it loads reproducibly on the target environment;
4. required packages can be made available offline;
5. intended GPU placement works without pathological offload;
6. throughput is potentially compatible with the global runtime budget.

Record:
- load success/error
- exact environment
- load time
- GPU placement
- peak VRAM
- latency / output-token throughput
- context limit
- package dependencies
- artifact/profile identity

No ARC-quality conclusion is drawn in Stage A.

## 6. Stage B — ARC capability screen

Freeze the benchmark definition before comparing candidates.

Use:
- development folds for prompt/parser/debug iteration;
- a versioned selection/checkpoint set opened only at planned model-selection points;
- a separately sealed checkpoint set for preregistered confirmation batches;
- an exposure ledger excluding or flagging tasks contaminated by task-specific public
  code/reference handling.

Once a sealed set is opened, record that exposure. Do not continue calling a repeatedly
consulted set "untouched". Exact split sizes belong in versioned configs, not this protocol.

Use matched budgets where practical. When exact matching is impossible, normalize or explicitly report:
- candidate count K
- generated tokens
- wall/GPU time
- number of refinement rounds
- augmentation count

Measure:
- structured-output parse rate
- executable-candidate rate
- demo-consistency (exact fit on all demonstrations)
- distinct valid hypotheses at fixed K
- candidate-oracle success at fixed K
- end-to-end checkpoint exact-match contribution
- unique solves over the deterministic baseline
- GPU-seconds per solved output
- representation/augmentation consistency
- failure categories

## 7. Selection rule

Do not choose solely by a single scalar score.

Construct an accuracy/runtime/resource Pareto view.

A model with slightly lower proposal accuracy can be preferable if it:
- generates substantially more useful candidates per second;
- yields more diverse candidates;
- is more consistently parseable/executable;
- leaves more compute for verification/search/refinement;
- has complementary failures.

Primary question:

> Which configuration improves end-to-end ARC exact-match on the versioned selection /
> checkpoint protocol most within the competition resource budget?

Never infer generalization from demo-consistency alone.

## 8. Routing and ensembles

Do not force one global winner.

Possible evidence-based outcomes:
- one default model
- deterministic solver first, model fallback
- small/fast model first, stronger model on unresolved tasks
- specialist routing based on pre-test task features
- two-model ensemble
- no model for some task families
- abandonment of a candidate family

A router/ensemble is accepted only if:
- evaluated on frozen held-out data;
- compared with single-model baselines;
- runtime cost is included;
- the router itself is ablated.

## 9. Stopping rule

Model selection must not become unlimited model shopping.

Stop expanding the shortlist when:
- all planned candidate archetypes are represented;
- new candidates fail Stage A;
- new candidates do not materially improve the held-out Pareto frontier;
- model experimentation consumes time better spent on reasoning/search research.

Kaggle public-leaderboard submissions are not a model-selection oracle.

## 10. Reproducibility and result traceability

Every claim-bearing model-selection result must reference the project's general result-provenance manifest.
For model comparisons, the manifest must additionally make the model profile(s), artifact fingerprint(s),
fixed split/task-list identity, candidate/token/time budget, and benchmark protocol explicit.

Preserve:
- shortlist rationale
- rejected candidates
- exact model profiles
- prompt/rendering profile IDs and fingerprints
- artifact fingerprints
- fixed benchmark task IDs/split versions
- exposure ledger
- matched-compute settings
- run manifests
- negative results
- selection rationale

Record model outputs used by important downstream experiments when practical so
model-independent components can be replayed locally. Important generated candidates
should retain enough source/parent lineage to connect model profile + prompt profile to
verification, repair, ranking, and eventual prediction selection.

## 11. Paper / Solution Writeup value

Systematic model selection can support:
- Theory: why the chosen component works
- Completeness: how the component was selected
- Universality: independence from a single checkpoint
- Progress: reusable evidence about ARC model behavior

It is not automatically Novelty.

The model-selection story matters only if it connects to a real working solver and measured ARC results.

The final answer to "why this model?" should be experimental evidence, not an after-the-fact justification.
