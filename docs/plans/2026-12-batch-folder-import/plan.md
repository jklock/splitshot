# Batch Folder Import Plan

## Goal

Deliver the direct workflow:

`import folder -> identify every video -> inspect/correct results -> update
settings on first video -> export`

Each video becomes an individual project stage, receives its automatic
PractiScore assignment and real stage name, and can be processed without manual
filename sorting.

## Established implementation seams

- `choose_local_path()` / `choose_local_path_macos()` in
  `src/splitshot/browser/server.py` already use native file and directory
  pickers. Add a dedicated media-folder kind rather than repurposing project
  folder selection.
- `ProjectController.create_stage()` creates isolated stage state and seeds
  settings defaults; `import_stage_primary()` copies media into project
  `Input/` through `_stage_project_input_path()`.
- Media UI is owned by `src/splitshot/browser/static/panes/media-pane.js`.
- API routes are declared in the POST route map in `browser/server.py`.
- Queue processing copies presentation fields from `global_settings_stage_id`
  via `_copy_stage_presentation_settings()` and leaves media/analysis/scoring
  stage-local.

## Batch transaction contract

1. Require an open project, imported PractiScore source, and selected
   competitor. The UI must identify the missing prerequisite before opening the
   folder picker.
2. Select one directory, enumerate direct child supported video files, sort by
   normalized filename, and show count before processing. Do not recurse unless
   a future explicit option adds it.
3. For each file: create an isolated stage, copy/probe it into `Input/`, and
   record progress. A per-file failure remains in the result list and does not
   cancel other imports.
4. Invoke the durable assignment service after all viable stages are analyzed.
   Apply real stage names/results and retain assignment evidence.
5. Automatically queue every created stage and select the first successful
   stage as Global Settings Primary. This aligns with the existing queue
   propagation behavior: edit presentation settings once, then export.
6. Return a batch result model containing input order, imported stage IDs,
   assignments, missing-video official stages, repeated-stage conflicts,
   per-file failures, and completion status. Persist it so a reopen retains the
   validation screen.

## UI plan

Add **Import Stage Folder** to Media. The action shows a non-blocking progress
state with current file, total count, current phase (`copy`, `ShotML`,
`assign`), and cancel-after-current-file behavior.

On completion, show an **Import Results** section with one row per video:

- source filename;
- assigned Stage number and actual PractiScore name;
- observed/official time, delta, confidence, and assignment reason;
- assignment selector and re-identify action.

Below it, show **Missing Videos** for official stages with no assigned video
and **Repeated Assignments** when applicable. These are informative and editable
in-app, never a blocker to exporting.

## Staged changes

### Stage 1 — picker, enumeration, and controller transaction

Add native folder selection, safe supported-extension filtering, deterministic
enumeration, and a controller entry point that owns the full batch lifecycle.
Do not implement batch logic in JavaScript or in a request handler.

### Stage 2 — asynchronous API/job lifecycle

Use the server's existing processing-job/status conventions so the browser stays
responsive during media probing and ShotML. Add status snapshots, cancellation,
and completion/error reporting; ensure project save occurs only at coherent
transaction boundaries.

### Stage 3 — results/correction UI

Add Media controls and results tables. Correction calls the assignment
controller operation rather than directly mutating browser state. Refresh
queue/global-primary state after every correction.

### Stage 4 — workflow hardening

Verify importing into a new and an existing project, copy-name collisions,
empty folders, unsupported files, a single failed file, stage-count mismatch,
save/reopen, edit-first-stage setting propagation, and individual export.

## Acceptance criteria

- Folder import creates one independently editable stage per supported video.
- Every created stage has an automatic assignment and its PractiScore stage
  name before the results screen appears.
- Official stages lacking a video appear in Missing Videos.
- The user can edit first-stage presentation settings once and process all
  queued stages with the existing global-settings behavior.
- Cancellation and individual-file errors leave a valid, reopenable project.

## Targeted verification

Add controller/API/browser fixtures using tiny test videos and a PractiScore
report. Run focused tests first, then the `media`, `analysis`, `scoring`,
`domain`, `persistence`, `browser`, and `export` suites. Run the existing
Playwright/Electron workflow only after browser coverage is green.
