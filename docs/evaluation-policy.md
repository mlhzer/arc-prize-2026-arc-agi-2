# Evaluation policy

Authority for evidence terminology and set-use rules.
Exact task lists and split sizes belong in future versioned configs and must
be justified before use. This document does not choose split percentages.

Live competition scoring rules are recorded in
`docs/sources/competition-constraints.md`.
Contamination history is recorded in `docs/exposure-ledger.md`.

## Canonical evidence taxonomy

1. **Development folds**
   Versioned training-task folds used for everyday iteration, debugging, and
   prompt/parser work.

2. **Decision set**
   A fixed disjoint task list opened only at scheduled architecture or model
   decisions. Not a daily optimization loop.

3. **Sealed local confirmation**
   A hash-committed local task list used only for preregistered confirmation
   batches. "Sealed" is a procedural control. It is not equivalent to hidden
   Kaggle data.

4. **Official public evaluation**
   The 120 calibrated public evaluation tasks. Sparse public-benchmark
   evidence, not the everyday optimization loop.

5. **Kaggle semi-private / public-leaderboard evidence**
   Sparse hidden evidence from scored or public-leaderboard notebook runs.
   Not a model-shopping oracle.

6. **Final-private evidence**
   Final ranking evidence only. Used for official private standings and
   release claims, not development.

## Exposure transitions

- Once a supposedly sealed set is inspected, record the exposure. Either
  treat it as a decision set or create a new sealed list.
- Never continue calling repeatedly inspected evidence "untouched".
- Official public evaluation is not the everyday optimization loop.
- The Kaggle public leaderboard is not a model-selection oracle.
- Explicitly target-exposed tasks cannot support sealed-confirmation claims.
- The packaged placeholder test file is duplicated training data and cannot
  support held-out claims.
- Version and hash every ordered task list before using it as evidence.

## Metrics

Primary metric:

- exact success per task test output under pass@2
  (`attempt_1` or `attempt_2` exactly equals the known solution)

Secondary diagnostics:

- whole-task success
- pixel accuracy
- coverage / failure categories
- oracle-at-K
- runtime and memory
- candidate parse, executable, and demo-fit rates
- unique solves over a declared baseline

Demo-consistency is a filter or diagnostic. It is not evidence of
generalization.

Pixel accuracy is diagnostic only.

When outputs from the same task are correlated, statistical resampling and
uncertainty estimates must cluster by task.

## Claim discipline

Every important change follows:

hypothesis -> baseline -> intervention -> controlled experiment -> metric ->
result -> conclusion

Keep development, decision, sealed-confirmation, Kaggle-public, and
final-private evidence separate. A result may be cited only with a
reproducible run record once Phase 1 creates that mechanism.
