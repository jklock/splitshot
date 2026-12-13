# Condensed Overlay TODO

## Prework complete

- [x] Located model, serialization, renderer, browser-pane, API, and
  presentation-inheritance seams.
- [x] Chosen a structured overlay source rather than fragile formatted text.
- [x] Defined persistence defaults and preview/export parity requirements.

## Implementation

- [ ] Extend `OverlayTextBox` and dict conversion in
  `src/splitshot/domain/models.py`; add migration/load tests.
- [ ] Add structured condensed-summary content and Qt drawing to
  `src/splitshot/overlay/render.py`.
- [ ] Add matching browser preview drawing and geometry to
  `src/splitshot/browser/static/panes/overlay-pane.js`.
- [ ] Add controls and payload normalization in Overlay UI and `app.js`.
- [ ] Include the fields in application defaults and global presentation
  settings propagation.

## Tests

- [ ] Model round-trip: defaults, custom lines, legacy project data.
- [ ] Renderer: requested values/order, grid on, grid off, zero values.
- [ ] Browser: add/edit/drag/save/reload and preview parity.
- [ ] Export: rendered output includes/excludes lines as selected.

## Completion gate

- [ ] Focused tests pass.
- [ ] Relevant `domain`, `browser`, and `export` suites pass.
- [ ] Manual preview/export comparison completed for one imported stage.
