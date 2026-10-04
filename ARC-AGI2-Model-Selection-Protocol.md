# ARC-AGI-2 Model Selection Protocol

STATUS: later-phase experimental protocol.
This file is not current competition-rule authority and is not a Phase-1
implementation plan. Do not begin the model tournament from this document.

Live competition facts: `docs/sources/competition-constraints.md`
Evidence terminology: `docs/evaluation-policy.md`
Phase-1 contracts: `docs/contracts/phase1-contracts.md`

## 1. Principle

The solver is model-agnostic at its contract boundary, not at every
implementation detail.

Replacing Candidate A with Candidate B must not require changes to ARC core
logic.

## 2. Compatibility envelope

Start later with offline/local text causal LMs that can propose explicit
hypotheses or programs and that load in the target NVIDIA/Kaggle
environment. Do not build a universal loader. Add an adapter only when a
materially different family has an evidence-based reason to enter.

## 3. Identity layers

Keep these separate:

- **Artifact identity**: source repository, immutable revision, load-bearing
  file hashes, license declaration.
- **Immutable inference profile**: artifact ID, adapter/loader family,
  tokenizer/rendering hash, generation/stop settings, quantization, dtype,
  context limit, trust_remote_code policy. Changing an inference-relevant
  field creates a new profile.
- **Runtime binding**: logical resource ID to a host-specific path. Bindings
  are not part of profile identity.
- **Run evidence**: environment, metrics, and artifacts. Runs reference
  profiles. Profiles do not store experiment IDs or measured results.

## 4. Shortlist

Keep the shortlist small. Admit a candidate only for a stated advantage.
Record admission and rejection reasons. Do not add models because a
development score plateaued.

## 5. Stage A — infrastructure and eligibility

Later required gate. A candidate survives only if competition/license
compatibility, offline packaging, target-environment loading, intended GPU
placement without pathological offload, and plausible throughput are
verified.

No ARC-quality conclusion is drawn in Stage A.

Current Candidate A package facts are provenance only. Kaggle Stage A,
utility hardening, and host eligibility clarification remain unfinished.

## 6. Stage B — ARC capability

Freeze the benchmark before comparing candidates.

Use the canonical evidence classes:

- development folds for prompt/parser/debug iteration;
- a decision set opened only at planned selection points;
- sealed local confirmation for preregistered batches;
- the exposure ledger to flag or exclude contaminated tasks.

Once a sealed set is opened, record that exposure. Do not call a repeatedly
consulted set untouched. Exact split sizes belong in versioned configs.

Use matched budgets or report the normalization explicitly.

Measure, with defined denominators:

- structured-output parse rate
- executable-candidate rate
- demo-consistency, not treated as generalization
- distinct valid hypotheses at fixed K
- candidate-oracle success at fixed K, as an upper bound
- end-to-end exact-match contribution on the decision set
- unique solves over the deterministic baseline
- GPU-seconds per solved output
- failure categories

## 7. Selection rule

Do not choose solely by one scalar. Prefer an accuracy/runtime/resource
Pareto view. Primary question: which configuration improves official
per-output pass@2 on the declared decision/confirmation protocol within the
competition budget?

Never infer generalization from demo-consistency. Do not use the Kaggle
public leaderboard as a model-selection oracle.

## 8. Routing and ensembles

Accepted only after frozen-data ablation against single-model baselines,
including runtime cost. The router itself must be ablated.

## 9. Stopping rule

Stop expanding the shortlist when planned archetypes are represented, new
candidates fail Stage A, the decision-set Pareto frontier does not improve,
or model shopping consumes time better spent on reasoning/search research.

## 10. Traceability

Claim-bearing model-selection results must use the project run-evidence
contract and name the artifact ID, inference profile, task-list hash,
budgets, and protocol version. Preserve rejected candidates and negative
results.
