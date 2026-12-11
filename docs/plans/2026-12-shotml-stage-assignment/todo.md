# Durable ShotML Stage Assignment TODO

## Prework complete

- [x] Located ShotML inference, PractiScore parsing, per-stage storage, and
  existing all-stage hydration behavior.
- [x] Defined always-assigned, global, deterministic matching semantics.
- [x] Defined missing-stage reporting separately from video assignment.

## Implementation

- [ ] Define typed candidate, evidence, ranking, assignment, and summary
  models with project serialization.
- [ ] Add complete per-competitor stage-result extraction to PractiScore parser.
- [ ] Implement explainable pair scoring and global minimum-cost assignment.
- [ ] Implement bounded ShotML recovery/retry and evidence capture for a
  specified stage.
- [ ] Add controller APIs for automatic assignment, manual reassignment, and
  requested re-identification.
- [ ] Preserve manual overrides and recompute missing-video/conflict summaries.

## Tests

- [ ] Pure matcher: exact, close, reordered, ties, duplicates, count mismatch.
- [ ] Rulesets: USPSA/IPSC raw timing and IDPA final-time behavior.
- [ ] ShotML: normal evidence, fallback attempt selection, retry bounds.
- [ ] Persistence: round-trip evidence and manual override.
- [ ] Controller: correct stage hydration and no cross-stage state leakage.

## Completion gate

- [ ] Every fixture video has an assignment.
- [ ] Missing official stages are reported accurately.
- [ ] Determinism and global-optimum tests pass.
- [ ] Relevant `analysis`, `scoring`, `domain`, and `persistence` suites pass.
