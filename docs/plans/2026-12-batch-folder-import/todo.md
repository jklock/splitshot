# Batch Folder Import TODO

## Prework complete

- [x] Located native picker, Media pane, stage import/copy, API routing, and
  queue/global-settings seams.
- [x] Defined folder transaction, saved result model, UI results, and failure
  isolation behavior.
- [x] Aligned the workflow with existing presentation-only inheritance.

## Implementation

- [ ] Add a native media-folder picker and supported-video enumeration helper.
- [ ] Add persisted batch-import/result models and migration defaults.
- [ ] Implement controller batch transaction with copy/probe, ShotML, global
  assignment, score hydration, queue setup, and coherent persistence.
- [ ] Add API route and processing-job status/cancel integration.
- [ ] Add Media action, progress UI, results table, missing-video and repeated
  assignment sections.
- [ ] Add assignment correction/re-identify interactions and queue refresh.

## Tests

- [ ] Enumeration: sort, extensions, empty directory, collision-safe copies.
- [ ] Controller: stage creation, independent state, per-file failure isolation,
  automatic queue/global primary, save/reopen.
- [ ] API: prerequisites, status, cancel, and structured result payload.
- [ ] Browser: import → result correction → first-stage overlay edit → queue
  export.
- [ ] Packaged/native-picker contract coverage where existing test hooks allow.

## Completion gate

- [ ] Batch test fixture assigns every video and identifies missing official
  stages.
- [ ] Existing single-stage import behavior remains unchanged.
- [ ] Focused tests and relevant suites pass.
- [ ] One manual end-to-end desktop run confirms the requested workflow.
