# Durable ShotML Stage Assignment Plan

## Goal

For every imported video, always select the most likely PractiScore stage for
the selected competitor. The assignment must use ShotML beep-to-final-shot
timing, be global across the folder, be deterministic, preserve its evidence,
and remain fully editable in SplitShot.

There is no video-level `Unmatched` result. Confidence is diagnostic only. A
weak result remains an assignment with its evidence and alternatives visible.

## Established implementation seams

- `ProjectController.analyze_primary()` in `src/splitshot/ui/controller.py`
  calls ShotML, saves beep/shot analysis, passes `raw_seconds` to the detector
  as `last_shot_raw_seconds`, and records a run summary.
- `ImportedStageScore` in `src/splitshot/domain/models.py` holds match type,
  stage name/number, `raw_seconds`, `final_time`, points down, and penalties.
- `src/splitshot/scoring/practiscore.py` parses competitor/stage rows;
  `describe_practiscore_file()` exposes all stage options, while
  `import_practiscore_stage()` hydrates a selected stage.
- `_import_practiscore_source_for_all_stages()` already demonstrates safe
  per-stage PractiScore hydration in the controller.
- `ProjectStage.analysis` and `.scoring` are independent. Do not use project
  active-stage state as batch-analysis storage.

## Matching contract

1. Build the candidate list from every official stage for the selected
   competitor. Use the score format's official timing comparison value:
   `raw_seconds` when available; otherwise `final_time`.
2. For each video, run the normal ShotML pipeline, calculate observed time as
   final detected shot minus beep, and retain all detector evidence.
3. If detector quality is weak, retry using bounded alternate ShotML settings
   and the official-time anchor already supported by `analyze_video_audio`.
   Retain the best evidence; never overwrite user corrections.
4. Score every video/stage pair with an explainable cost: timing delta,
   detector quality, final-shot-anchor agreement, and retry penalty. Persist
   each component, not only a percentage.
5. Solve one global minimum-cost assignment for the whole import. Do not match
   video files greedily in file order. Use a deterministic tie break: stage
   number then normalized input path.
6. When counts differ, still assign every video. Prefer a one-to-one mapping
   where possible; permit explicitly recorded repeated-stage assignments when
   there are more videos than official stages.
7. Compare official candidates to assigned stages afterward. Official stages
   without an assigned video are `Missing video`, never a failed video match.

## Persistence contract

Add an assignment record to `ProjectStage` (or a dedicated stage-analysis
subrecord) containing: source version, observed milliseconds, official seconds,
chosen stage number/name, absolute delta, confidence, ranking, runner-up,
quality inputs, retry summaries, assignment reason, and override flag. Store
candidate rankings sufficiently to show/edit the result after reopening.

An explicit user reassignment sets `override_flag=True`, hydrates the new
PractiScore result, updates the batch summary, and must not be overwritten by
later automatic retries unless the user requests re-identification.

## Staged changes

### Stage 1 — pure candidate and assignment service

Create a dependency-free service under `src/splitshot/analysis/` or
`src/splitshot/scoring/` with typed inputs/outputs. It receives observed
evidence and official candidates, returns a complete deterministic assignment,
including repeated mappings and missing official stages. It must be unit-testable
without Qt, FFmpeg, or browser state.

### Stage 2 — all-stage PractiScore extraction

Extend PractiScore parsing with an API that returns `ImportedStageScore`-grade
records for every stage for the selected competitor, rather than only the
currently selected stage. Preserve source-specific values and source metadata.

### Stage 3 — batch-safe ShotML analysis

Extract active-project-only analysis operations into a function that can fill a
specified `ProjectStage`. Reuse normal ShotML settings and anchor semantics;
avoid selecting each stage in the UI merely to analyze it. Implement bounded
retries and save their evidence.

### Stage 4 — hydration and corrections

Hydrate chosen PractiScore data, stage label, imported stage number/name, and
stage timing data from the assignment. Add controller operations to reassign a
video and rerun only requested stages. Recompute the match summary after each
change.

## Acceptance criteria

- Every input video receives a saved stage assignment on every supported run.
- The same inputs yield the same mapping, ranking, and missing-video report.
- Match-wide assignment beats or equals greedy assignment cost on an adversarial
  fixture.
- A manual correction survives save/reopen, queue processing, and optional
  reanalysis.
- Each decision displays observed time, official time, delta, confidence,
  runner-up, and retry history.

## Targeted verification

Add pure unit fixtures for USPSA/IPSC and IDPA values, reordered filenames,
near timings, bounded retry selection, repeated-stage mapping, missing official
stages, and user overrides. Then run analysis, scoring, domain, and persistence
suites before browser integration tests.
