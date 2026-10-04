# Authoritative current competition and source ledger

Verification date: 2026-10-04.
This file is the tracked authority for time-sensitive ARC Prize 2026 /
ARC-AGI-2 competition facts. Other project documents should link here instead
of duplicating volatile rules.

Saved local `Rules/` and `Overview/` snapshots are not authoritative for live
constraints. `Rules/Rules.txt` was empty at Phase 0. `Overview/Overview.txt`
was a partial copy and contains stale or misplaced wording.

Re-fetched during this closeout: ARC Prize pages listed below. Direct
Kaggle Overview/Rules HTML fetches returned navigation chrome only;
Kaggle Rules text was recovered from the same-date indexed official page
and confirms the Phase-0 observations. Do not silently reconcile official
conflicts.

Status values: `CONFIRMED`, `CONFLICT`, `UNRESOLVED`.

## Identity

| Fact | Source | Authority | Status | Notes |
| --- | --- | --- | --- | --- |
| ARC-AGI-2 is the static-grid / static reasoning track | https://arcprize.org/competitions/2026/arc-agi-2 ; https://arcprize.org/competitions/2026 | ARC Prize | CONFIRMED | Interactive environments belong to ARC-AGI-3. |
| Competition slug / Kaggle host page | https://www.kaggle.com/competitions/arc-prize-2026-arc-agi-2 | Kaggle | CONFIRMED | Featured Code Competition. |
| Official objective includes 85% on the private evaluation set within Kaggle efficiency limits | https://arcprize.org/competitions/2026/arc-agi-2 | ARC Prize | CONFIRMED | Efficiency limits are those of the Kaggle runtime. |

## Execution mechanics

| Fact | Source | Authority | Status | Notes |
| --- | --- | --- | --- | --- |
| Submissions are Kaggle notebooks, not uploaded prediction files | https://arcprize.org/competitions/2026/arc-agi-2 ; https://www.kaggle.com/competitions/arc-prize-2026-arc-agi-2 ; https://www.kaggle.com/docs/competitions | ARC Prize + Kaggle | CONFIRMED | Code Competition mechanics. |
| Output file must be named `submission.json` | https://www.kaggle.com/competitions/arc-prize-2026-arc-agi-2 | Kaggle Overview | CONFIRMED | Schema details also appear in the official sample file. |
| CPU notebook runtime <= 12 hours | https://www.kaggle.com/competitions/arc-prize-2026-arc-agi-2 | Kaggle Overview | CONFIRMED | |
| GPU notebook runtime <= 12 hours | https://www.kaggle.com/competitions/arc-prize-2026-arc-agi-2 | Kaggle Overview | CONFIRMED | |
| Internet disabled for evaluation / submission | https://arcprize.org/competitions/2026 ; https://www.kaggle.com/competitions/arc-prize-2026-arc-agi-2 | ARC Prize + Kaggle | CONFIRMED | Hosted APIs cannot be runtime dependencies. |
| L4x4 advertised, 96 GB aggregate GPU memory, internet disabled, competition-restricted, 2x older T4x2/P100 quota | https://www.kaggle.com/competitions/arc-prize-2026-arc-agi-2 | Kaggle Overview | CONFIRMED | Aggregate memory is not evidence of single-GPU fit. |
| ARC Prize track page still says hardware/compute limits will be announced at launch | https://arcprize.org/competitions/2026/arc-agi-2 | ARC Prize | CONFLICT | Conflicts with the current Kaggle L4x4 offering. Use Kaggle as the runtime authority until organizers reconcile the pages. |
| Hidden test replacement / exact mount path during rerun | not documented in inspected official pages | n/a | UNRESOLVED | Public package contains placeholder test tasks. Requires a Kaggle rerun to observe. |

## Scoring and submission schema

| Fact | Source | Authority | Status | Notes |
| --- | --- | --- | --- | --- |
| Exactly two attempts per test input: `attempt_1` and `attempt_2` | https://www.kaggle.com/competitions/arc-prize-2026-arc-agi-2 ; https://arcprize.org/competitions/2026/arc-agi-2 | Kaggle + ARC Prize | CONFIRMED | |
| Scoring unit is the task test output, not the whole task | https://www.kaggle.com/competitions/arc-prize-2026-arc-agi-2 ; https://arcprize.org/competitions/2026/arc-agi-2 | Kaggle + ARC Prize | CONFIRMED | Either attempt may match exactly. Multi-output tasks contribute multiple units. ARC Prize wording also says "score 1 for that task" in one sentence and "average across all task test outputs" in the next; treat the denominator as test outputs. |
| `submission.json` is keyed by task ID; values are ordered lists matching test-input order | https://www.kaggle.com/competitions/arc-prize-2026-arc-agi-2 | Kaggle Overview | CONFIRMED | Every listed challenge task ID must appear. |
| Live/public leaderboard uses approximately 50% of hidden test data; remainder determines final standings | https://www.kaggle.com/competitions/arc-prize-2026-arc-agi-2/leaderboard | Kaggle | CONFIRMED | |
| Public / semi-private / private roles | https://arcprize.org/arc-agi/2 | ARC Prize | CONFIRMED | Training 1000 public; public eval 120; semi-private 120 for live Kaggle/ARC leaderboard; private 120 for final Kaggle standings. |

## Dates

| Fact | Source | Authority | Status | Notes |
| --- | --- | --- | --- | --- |
| Start: 2026-03-25 | https://arcprize.org/competitions/2026 ; Kaggle Overview Timeline | ARC Prize + Kaggle | CONFIRMED | |
| Entry / team-merger deadline: 2026-10-26 | Kaggle Overview Timeline | Kaggle | CONFIRMED | 11:59 PM UTC unless organizers change the timeline. |
| Final competition submission: 2026-11-02 | https://arcprize.org/competitions/2026 ; Kaggle Overview Timeline | ARC Prize + Kaggle | CONFIRMED | |
| Paper deadline: 2026-11-08 | https://arcprize.org/competitions/2026 ; https://arcprize.org/competitions/2026/paper | ARC Prize | CONFIRMED | |
| Results: 2026-12-04 | https://arcprize.org/competitions/2026 ; Kaggle Overview Timeline | ARC Prize + Kaggle | CONFIRMED | |

## Limits, teams, and external resources

| Fact | Source | Authority | Status | Notes |
| --- | --- | --- | --- | --- |
| One scored submission per day; select up to two final submissions | https://www.kaggle.com/competitions/arc-prize-2026-arc-agi-2/rules | Kaggle Rules | CONFIRMED | |
| Maximum team size is five | https://www.kaggle.com/competitions/arc-prize-2026-arc-agi-2/rules | Kaggle Rules | CONFIRMED | |
| External public data and pretrained models are allowed subject to accessibility, cost, licensing, and winner obligations | https://www.kaggle.com/competitions/arc-prize-2026-arc-agi-2 ; https://www.kaggle.com/competitions/arc-prize-2026-arc-agi-2/rules | Kaggle Overview + Rules | CONFIRMED | Binding rules are broader than a local "freely and publicly available" summary. Reasonableness/cost tests apply. |
| Competition-data access is described as Apache-2.0, with a redistribution restriction to persons who have not accepted the rules | https://www.kaggle.com/competitions/arc-prize-2026-arc-agi-2/rules | Kaggle Rules | CONFIRMED | Keep competition data out of Git. |

## Open source, prizes, and writeups

| Fact | Source | Authority | Status | Notes |
| --- | --- | --- | --- | --- |
| Prize-eligible participants must open source their solutions | https://arcprize.org/competitions/2026 ; https://www.kaggle.com/competitions/arc-prize-2026-arc-agi-2/rules | ARC Prize + Kaggle | CONFIRMED | Exact license wording conflicts; see below. |
| ARC-AGI-2 Solution Writeup prize exists and is scored on Accuracy, Universality, Progress, Theory, Completeness, Novelty | https://arcprize.org/competitions/2026/arc-agi-2 ; https://www.kaggle.com/competitions/arc-prize-2026-arc-agi-2/rules | ARC Prize + Kaggle | CONFIRMED | Name conflict: ARC Prize says "Grand Prize"; Kaggle Rules say "Innovation Prize". Same six-criterion writeup prize in both. |
| Paper Prize is a separate track requiring a linked Kaggle submission | https://arcprize.org/competitions/2026/paper | ARC Prize | CONFIRMED | The paper need not have a high score. Official paper guidance says not to report training-set performance. |
| >=85% bonus mechanism | https://arcprize.org/competitions/2026/arc-agi-2 versus https://www.kaggle.com/competitions/arc-prize-2026-arc-agi-2/rules | ARC Prize vs Kaggle | CONFLICT | ARC Prize: first eligible private-set 85% solution, otherwise intended to roll to 2027. Kaggle Rules: unlock if a team reaches 85% on the competition leaderboard, then split among the top five qualifying teams. Do not reconcile. |
| Winner / authored-code license wording | https://arcprize.org/competitions/2026 versus https://www.kaggle.com/competitions/arc-prize-2026-arc-agi-2/rules | ARC Prize vs Kaggle | CONFLICT | ARC Prize: authored code/methods under a permissive public-domain license such as CC0 or MIT-0; third-party code at least under a shareable OSI license such as Apache-2.0 or GPLv3. Kaggle Rules: winning submission/source under CC-BY-4.0 and an OSI-approved license that does not limit commercial use; plus OSAID-style open system/model/weights language and a pretrained-model incompatible-license carve-out. Legal eligibility is unresolved until organizers clarify. |

## Use policy

Do not make legal-eligibility, prize-eligibility, or model-eligibility claims
stronger than this ledger supports. Until written host clarification exists,
use the stricter reproducible/open-source posture and keep conflicts visible.
