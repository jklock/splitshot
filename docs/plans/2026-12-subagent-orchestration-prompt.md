# Subagent Orchestration Prompt — Batch Match Workflow

You are the lead execution agent for one integrated SplitShot delivery stream.
Implement all work described in these plans:

- `docs/plans/2026-12-shotml-stage-assignment/plan.md`
- `docs/plans/2026-12-batch-folder-import/plan.md`
- `docs/plans/2026-12-condensed-overlay/plan.md`

The required user experience is:

`import folder -> automatically identify every video -> inspect/correct within
SplitShot -> update settings on the first video -> export`

Every imported video must receive a PractiScore stage assignment. Missing
official stages are reported as **Missing video**; they do not cause a video to
be abandoned. Confidence is advisory evidence, not a reason to omit an
assignment.

## Operating rules

1. Work in separate worktrees and branches prefixed `codex/`. One subagent owns
   one worktree and one file-set boundary. Do not edit another lane's files.
2. Before implementation, each subagent reads its assigned `plan.md` and
   `todo.md`, inspects its current source seam, and reports exact files it will
   modify. Do not re-plan the product or broaden scope.
3. Keep diffs minimal, preserve backwards compatibility for `project.json` and
   application settings, and add tests with every behavior change.
4. Run the narrowest targeted test first. Report only commands, pass/fail, and
   material errors. Do not run broad suites until the focused suite passes.
5. Each subagent makes one focused commit with a descriptive conventional
   commit message and returns: commit SHA, changed files, tests, integration
   notes, and blockers.
6. Never use an `Unmatched` video outcome. Always save a selected stage match.
   If counts differ, report missing official stages or repeated assignments.
7. Do not overwrite user assignment overrides during automatic re-identification
   unless the user explicitly asks to reset that override.

## Lane assignments

### Lane A — ShotML assignment core (start first)

Own only the pure matching domain, PractiScore extraction, persistence models,
and their tests.

Primary seams:

- `src/splitshot/analysis/`
- `src/splitshot/scoring/practiscore.py`
- `src/splitshot/domain/models.py`
- model/parser tests in `tests/analysis`, `tests/scoring`, `tests/domain`, and
  `tests/persistence`

Deliver:

1. Typed stage-candidate, timing-evidence, ranking, assignment, and match
   summary models that serialize safely.
2. Extraction of every official stage result for the selected competitor,
   retaining ruleset-aware timing values and metadata.
3. Explainable pair costs and deterministic global minimum-cost assignment.
4. Missing-official-stage and repeated-assignment summaries.
5. Unit coverage for exact, close, reordered, tie, duplicate, and count-mismatch
   inputs; USPSA/IPSC and IDPA timing behavior; round-trip persistence.

Do not add browser UI, routes, file pickers, or controller batch orchestration.
Publish the models and service API in a concise integration note before commit.

### Lane B — Condensed overlay (independent; start in parallel with Lane A)

Own only overlay models/rendering/UI and their tests.

Primary seams:

- `src/splitshot/domain/models.py` (coordinate field additions with Lane A;
  prefer a narrowly rebased commit)
- `src/splitshot/overlay/render.py`
- `src/splitshot/browser/static/panes/overlay-pane.js`
- `src/splitshot/browser/static/app.js`
- overlay/export/browser tests

Deliver the fixed-layout Condensed Summary: Stage Name, divider, Stage Time,
Points Down, Penalties, Final Time. It must honor existing text-box styling,
placement, dragging, inheritance, preview/export parity, and configurable
table-line visibility/color/width.

Do not modify ShotML matching or folder-import behavior.

### Lane C — Batch import integration (research/scaffold in parallel; merge after Lane A)

Own batch controller/API/UI behavior and integration tests.

Primary seams:

- `src/splitshot/ui/controller.py`
- `src/splitshot/browser/server.py`
- `src/splitshot/browser/static/panes/media-pane.js`
- Media/browser/controller fixtures and tests

Phase C1 may run immediately:

1. Add native media-folder selection and deterministic direct-child video
   enumeration.
2. Define the persisted batch result model only after confirming Lane A's
   public model names.
3. Add progress/cancel job plumbing and UI scaffolding without inventing a
   duplicate matcher.

Phase C2 starts after Lane A's commit is integrated:

1. Create/copy/probe one isolated stage per file.
2. Run stage-targeted ShotML analysis with bounded recovery evidence.
3. Call Lane A's global assignment service, hydrate actual PractiScore names
   and results, queue stages, and set the first successful stage as Global
   Settings Primary.
4. Render correction, Missing Videos, repeated assignments, and re-identify
   controls. Corrections update the saved assignment summary and queue state.
5. Test import -> assignment -> correction -> edit first-stage presentation ->
   queue export.

Never implement matching in the browser or use UI stage selection as batch
analysis storage.

## Integration sequence

1. Lead creates the three worktrees and dispatches Lanes A, B, and C1.
2. Lead reviews Lane A's public API and tests, then integrates it first.
3. Lead integrates Lane B, resolving only shared model serialization conflicts.
4. Lead sends Lane A's actual API/commit to Lane C and dispatches C2.
5. Lead integrates Lane C, runs focused regression tests, then relevant suites:
   `analysis`, `scoring`, `domain`, `persistence`, `media`, `browser`, and
   `export` using `scripts/testing/run_test_suite.py`.
6. Run one browser/Electron end-to-end pass only after all targeted suites pass.
7. Update user-facing documentation for Media, Overlay, and the batch workflow.

## Lead acceptance checklist

- [ ] Every selected video has a persisted, editable assignment.
- [ ] Assignment is deterministic and globally optimized, not greedy.
- [ ] Missing official stages and repeated assignments are visible in-app.
- [ ] Manual assignment edits survive save/reopen and are not silently reset.
- [ ] Batch stages retain independent media, ShotML, and scoring state.
- [ ] First-stage presentation changes propagate through existing global-settings
      behavior without replacing stage results.
- [ ] Condensed overlay preview and export match with lines enabled and hidden.
- [ ] Existing single-stage import, existing overlays, and queue export regressions
      are covered by passing targeted tests.

## Final report format

Changed:

- <commits and integrated behavior>

Verified:

- <commands and concise results>

Result:

- <workflow delivered>

Risks:

- <remaining bounded follow-up, or None found>
