# Condensed Overlay Plan

## Goal

Add a configurable `condensed` overlay that renders a stage-result card: the
stage name, a divider, then rows for Stage Time, Points Down, Penalties, and
Final Time. It must match preview and exported video exactly and retain the
existing overlay controls, including an option to hide its table lines.

## Established implementation seams

- `OverlaySettings` and `OverlayTextBox` in
  `src/splitshot/domain/models.py` are serialized with the project and copied
  through stage presentation inheritance.
- `overlay_text_boxes_for_render()` is the compatibility boundary for legacy
  text boxes in the same module.
- `src/splitshot/overlay/render.py` is the export renderer. It already derives
  the authoritative timing/scoring values and paints Qt primitives.
- `src/splitshot/browser/static/panes/overlay-pane.js` owns Overlay editing,
  preview drafts, and text-box dragging. `app.js` delegates to it.
- `/api/overlay` in `src/splitshot/browser/server.py` persists the overlay
  payload through controller overlay setters.
- `ProjectController._copy_stage_presentation_settings()` in
  `src/splitshot/ui/controller.py` is the propagation path used by queued
  stages; it must copy the new configuration without copying media, ShotML, or
  score results.

## Data contract

1. Add `source="condensed_summary"` to the accepted overlay text-box sources.
2. Add these fields to `OverlayTextBox`, with backward-compatible defaults:
   `show_table_lines: bool = True`, `table_line_color: str = "#ffffff"`, and
   `table_line_width: int = 1`.
3. Do not cache result text. At render time build the four values from the
   active stage's `ImportedStageScore` and current Stage Time. This keeps
   PractiScore-authoritative Final/Points Down/Penalties behavior intact.
4. A condensed box has one dynamic header plus exactly these ordered rows:
   `Stage Time`, `Points Down`, `Penalties`, `Final Time`.
5. Continue applying the box's existing enabled state, location, explicit or
   auto size, background/text colors, opacity, shape, font properties, and
   lock-to-stack behavior. `show_table_lines=False` suppresses the divider and
   all cell lines, but not the row text.

## Staged changes

### Stage 1 — domain and persistence

Update model parsing/serialization and source validation. Ensure old projects
load with the default line settings and legacy text-box migration does not
convert or discard `condensed_summary` boxes.

### Stage 2 — single shared render model

Create a small structured result (header, row labels/values, measured cell
rectangles) in `overlay/render.py`. Use it for the Qt export path. Do not try
to encode table formatting into newline-delimited text.

Mirror the same geometry in the browser overlay renderer. Header width and row
columns must be measured from the configured font; the background dimensions
and padding must follow ordinary text-box sizing rules.

### Stage 3 — Overlay UI

Add **Condensed Summary** to the existing add-box choices. Render its standard
box controls plus Table Lines toggle, line color, and line-width controls.
Keep the metric selection editor out of this source: this layout intentionally
has the fixed four requested rows.

### Stage 4 — preview/export and propagation

Include fields in overlay payload normalization, dirty drafts, drag updates,
project save/load, settings defaults, and presentation-setting copies. Verify
the browser preview and exported frame use the same labels, values, and line
visibility.

## Acceptance criteria

- A user can add one condensed box, drag it, style it, resize it, save/reopen,
  and apply it from the global-settings primary to queued stages.
- Header shows canonical Stage Name; stage result fields reflect each stage's
  own PractiScore data after inheritance.
- Preview and export contain the same divider/grid when enabled and no lines
  when disabled.
- Existing manual, imported-summary, match-summary, and stage-name boxes load
  and render unchanged.

## Targeted verification

Run the focused model/overlay/export tests first, then browser Overlay tests.
Add a rendered-frame assertion for lines enabled and disabled before running
the relevant `export`, `domain`, and `browser` suites through
`scripts/testing/run_test_suite.py`.
