# Task exposure / contamination ledger

Schema version: 1
First recorded: 2026-10-04
Status: append-only historical evidence

This ledger records public task IDs or outputs that were explicitly embedded,
visualized, specially handled, or used as paper examples in inspected
third-party or official material during Phase 0.

Exposure is historical. Later deletion or quarantine of a reference artifact
does not make a previously exposed task unseen again.

Target-exposed tasks cannot support sealed-confirmation claims.

The official public evaluation set remains usable as sparse public-benchmark
evidence, but inherited reference ideas that were demonstrated on public-eval
or paper-example tasks carry prior-exposure flags even when exact target
grids were not copied.

The packaged `arc-agi_test_challenges.json` file is a training-prefix
placeholder and is never held-out evidence. See
`docs/sources/data-source-manifest.json`.

## Exposure classes

- `explicit_target`: a concrete output/target grid or input-to-output mapping
  was stored or recovered.
- `special_handling`: the ID appears in debug, smoke, claimed-solved, or
  other task-specific branches/lists without a recovered target grid.
- `official_example`: official paper or technical-document example.
- `placeholder_overlap`: identity overlap created by the official placeholder
  test package; not an independent hidden set.

## Seed records from Phase 0

| task_id | source/reference artifact | exposure_class | target_or_output_seen | date_first_recorded | implication |
| --- | --- | --- | --- | --- | --- |
| 00576224 | `Codes/arc-agi-2-copyable-program-search-atlas.ipynb`; `Codes/arc-agi-2-program-synthesis-dihedral-group-nca.ipynb`; `Codes/fork-of-nvarc-plus-adaptive.ipynb` | explicit_target | yes | 2026-10-04 | Exclude from sealed-confirmation claims. Public-training mapping and submission-style prediction were stored. |
| 0d3d703e | `Codes/arc-agi-2-copyable-program-search-atlas.ipynb`; also named in the program/NCA and adaptive notebooks | explicit_target | yes | 2026-10-04 | Exclude from sealed-confirmation claims. Public-training test mapping recovered from stored visualization. |
| 007bbfb7 | `Codes/arc-agi-2-program-synthesis-dihedral-group-nca.ipynb` | special_handling | no recovered target array | 2026-10-04 | Flag as reference-exposed. Do not treat later solves as uncontaminated public-eval evidence for this ID. |
| 00d62c1b | `Codes/arc-agi-2-program-synthesis-dihedral-group-nca.ipynb` | special_handling | no recovered target array | 2026-10-04 | Same as above. |
| 0c786b71 | `Codes/arc-agi-2-program-synthesis-dihedral-group-nca.ipynb` | special_handling | no recovered target array | 2026-10-04 | Same as above. |
| 0ca9ddb6 | `Codes/arc-agi-2-program-synthesis-dihedral-group-nca.ipynb` | special_handling | no recovered target array | 2026-10-04 | Same as above. |
| 1cf80156 | `Codes/arc-agi-2-program-synthesis-dihedral-group-nca.ipynb` | special_handling | no recovered target array | 2026-10-04 | Same as above. |
| 1e0a9b12 | `Codes/arc-agi-2-program-synthesis-dihedral-group-nca.ipynb` | special_handling | no recovered target array | 2026-10-04 | Same as above. |
| 12997ef3 | `Codes/arc-agi-2-program-synthesis-dihedral-group-nca.ipynb` | special_handling | no recovered target array | 2026-10-04 | Telemetry/example ID; flag before any sealed use. |
| 070dd51e | `Codes/fork-of-nvarc-plus-adaptive.ipynb` | special_handling | no | 2026-10-04 | Hardcoded smoke-test list. |
| 08ed6ac7 | `Codes/fork-of-nvarc-plus-adaptive.ipynb` | special_handling | no | 2026-10-04 | Hardcoded smoke-test list. |
| 0934a4d8 | NVARC lineage notebooks (`twin-lb33-verbatim.ipynb`, `33-89-sota-arc-agi2-minimal-perfpatch-solver.ipynb`, `arc-agi-2-nvarc-plus.ipynb`, `fork-of-nvarc-plus-adaptive.ipynb`) | special_handling | no recovered target grid; run logs only | 2026-10-04 | Evaluation debug subset. Exclude from sealed claims. |
| 36a08778 | NVARC lineage notebooks | special_handling | exact-match status and target dimensions disclosed | 2026-10-04 | Evaluation debug subset. Exclude from sealed claims. |
| 981571dc | NVARC lineage notebooks | special_handling | exact-match status and target dimensions disclosed | 2026-10-04 | Evaluation debug subset. Exclude from sealed claims. |
| aa4ec2a5 | NVARC lineage notebooks | special_handling | exact-match status and target dimensions disclosed | 2026-10-04 | Evaluation debug subset. Exclude from sealed claims. |
| e3721c99 | Official ARC-AGI-2 paper example | official_example | paper figure/example | 2026-10-04 | Official example exposure. Flag before sealed use. |
| 898e7135 | Official ARC-AGI-2 paper example | official_example | paper figure/example | 2026-10-04 | Official example exposure. Flag before sealed use. |
| cbebaa4b | Official ARC-AGI-2 paper example | official_example | paper figure/example | 2026-10-04 | Official example exposure. Flag before sealed use. |
| b5ca7ac4 | Official ARC-AGI-2 paper example | official_example | paper figure/example | 2026-10-04 | Official example exposure. Flag before sealed use. |

## Additional Phase-0 contamination mechanisms

These are not task-ID rows, but they constrain later evaluation claims:

- Exact-input retrieval overlay in `Codes/arc-agi-2-nvarc-plus.ipynb` attempted
  to map serialized public training inputs to stored solutions. Do not repair
  or reuse.
- Opaque ARC-specific checkpoints named in NVARC/Qwen reference notebooks have
  unknown training exposure.
- Cross-run QD archive in the adaptive fork is undocumented learned state.
- High-level ideas inherited from public references create methodological
  exposure even when exact targets are not copied.

New exposures must be appended. Do not rewrite historical rows.

## Phase-2 set exposure transitions

Appended 2026-10-04 after the frozen exact-fit experiment. Implementation
commit: `e01718882c5fda69b3a616aa98fd18a9088d6a1b`. These notes do not rewrite
the Phase-0 task rows above. They record set-level scoring, not manual
inspection of solution grids.

- `phase2-decision-v1` was scored from that clean commit. It is no longer an
  unopened decision set. Intervention 2/164 versus baseline 0/164, delta +2.
  The preregistered rule allowed one sealed confirmation run.
- `phase2-sealed-confirmation-v1` was scored exactly once after that decision
  result and is no longer sealed. Intervention 0/157 versus baseline 0/157,
  delta 0. The decision-set improvement failed confirmation. Do not cite this
  set as sealed again.
