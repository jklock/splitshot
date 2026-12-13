from __future__ import annotations

from pathlib import Path

import pytest

from splitshot.browser import server as browser_server_module
from splitshot.domain.models import (
    ImportedStageScore,
    Project,
    ShotEvent,
    StageAssignment,
    VideoAsset,
    project_from_dict,
    project_to_dict,
)
from splitshot.scoring.practiscore import PractiScoreStageImport
from splitshot.ui import controller as controller_module
from splitshot.ui.controller import ProjectController


def test_enumerate_media_folder_filters_direct_children_and_sorts_normalized_names(tmp_path: Path) -> None:
    (tmp_path / "zeta.MOV").write_bytes(b"video")
    (tmp_path / "Alpha.mp4").write_bytes(b"video")
    (tmp_path / "notes.txt").write_text("skip")
    nested = tmp_path / "nested"
    nested.mkdir()
    (nested / "inside.mp4").write_bytes(b"video")

    assert [Path(path).name for path in browser_server_module.enumerate_media_folder(tmp_path)] == [
        "Alpha.mp4",
        "zeta.MOV",
    ]


def test_media_folder_picker_uses_native_folder_prompt(monkeypatch) -> None:
    captured: dict[str, str] = {}

    def fake_run(command, capture_output, text, check):
        captured["script"] = command[2]

        class Result:
            returncode = 0
            stdout = "/tmp/videos\n"
            stderr = ""

        return Result()

    monkeypatch.setattr(browser_server_module.subprocess, "run", fake_run)

    assert browser_server_module.choose_local_path_macos("media_folder") == "/tmp/videos"
    assert "choose folder with prompt" in captured["script"]
    assert "Choose video folder" in captured["script"]


def test_media_pane_has_folder_import_preview_scaffold() -> None:
    source = Path("src/splitshot/browser/static/panes/media-pane.js").read_text()
    assert "Import Stage Folder" in source
    assert 'pickPath("media_folder"' in source
    assert 'callApi("/api/media/folder/preview"' in source
    assert 'callApi("/api/media/folder/import"' in source


def test_batch_import_result_round_trips_with_project() -> None:
    project = Project(batch_import_result={"rows": [{"stage_id": "stage-1"}], "missing_stage_numbers": [2]})
    restored = project_from_dict(project_to_dict(project))
    assert restored.batch_import_result == project.batch_import_result


def test_prepare_practiscore_batch_import_does_not_create_uncaptured_official_stages(
    tmp_path: Path,
) -> None:
    controller = ProjectController()
    controller.new_project()
    controller.save_project(str(tmp_path / "partial-footage.ssproj"))
    controller.set_practiscore_context(match_type="idpa", competitor_name="John Klockenkemper")

    source = Path(__file__).resolve().parents[2] / "example_data" / "IDPA" / "IDPA.csv"
    controller.prepare_practiscore_batch_import(str(source), source_name="IDPA.csv")

    assert controller.project.stages == []
    assert controller._practiscore_source_path is not None
    assert controller._practiscore_source_path.name == "IDPA.csv"


def test_batch_import_applies_penalties_from_the_matched_stage_import(
    monkeypatch, tmp_path: Path
) -> None:
    controller = ProjectController()
    controller.new_project()
    controller.save_project(str(tmp_path / "batch-import.ssproj"))
    controller.project.scoring.match_type = "uspsa"
    controller.project.scoring.competitor_name = "Ada"
    controller._practiscore_source_path = Path("scores.csv")

    def stage_import(number: int, seconds: float, penalties: float) -> PractiScoreStageImport:
        return PractiScoreStageImport(
            ruleset="uspsa_comstock",
            manual_penalties=penalties,
            penalty_counts={"procedural_errors": penalties},
            imported_stage=ImportedStageScore(
                match_type="uspsa",
                competitor_name="Ada",
                stage_number=number,
                stage_name=f"Stage {number}",
                raw_seconds=seconds,
            ),
        )

    def fake_import_primary(stage_id: str, path: str) -> None:
        stage = next(item for item in controller.project.stages if item.id == stage_id)
        stage.primary_media = VideoAsset(path=path)

    def fake_analysis() -> None:
        controller.project.analysis.beep_time_ms_primary = 0
        controller.project.analysis.shots = [ShotEvent(time_ms=10_000)]

    monkeypatch.setattr(controller, "import_stage_primary", fake_import_primary)
    monkeypatch.setattr(controller, "analyze_primary", fake_analysis)
    monkeypatch.setattr(controller, "_refresh_practiscore_comparison_for_active_stage", lambda: None)
    monkeypatch.setattr(
        controller_module,
        "import_practiscore_competitor_stages",
        lambda *_args, **_kwargs: [stage_import(1, 10.0, 3.0)],
    )

    result = controller.import_stage_folder(["captured-stage.mp4"])

    assert result["failures"] == []
    stage = controller.project.stages[0]
    assert stage.scoring.penalties == 3.0
    assert stage.scoring.penalty_counts == {"procedural_errors": 3.0}


def test_media_pane_renders_editable_batch_results() -> None:
    source = Path("src/splitshot/browser/static/panes/media-pane.js").read_text()
    assert "Import Results" in source
    assert "Missing Videos" in source
    assert "Repeated Assignments" in source
    assert "Observed / Official / Delta" in source
    assert "media-batch-results-table" in source
    assert "/api/media/folder/correct" in source
    assert "/api/media/folder/reidentify" in source
    assert "/api/media/folder/status" in source
    assert "/api/media/folder/cancel" in source
    assert "media-batch-correction-modal" in Path("src/splitshot/browser/static/index.html").read_text()
    assert "windowObject.prompt" not in source


def test_condensed_summary_browser_preview_uses_the_export_table_contract() -> None:
    source = Path("src/splitshot/browser/static/panes/overlay-pane.js").read_text()
    styles = Path("src/splitshot/browser/static/styles/components.css").read_text()

    assert "applyCondensedSummaryPreview" in source
    assert "show_table_lines: box.show_table_lines" in source
    assert "table_line_color: box.table_line_color" in source
    assert "table_line_width: box.table_line_width" in source
    assert "condensed-summary-row" in styles
    assert "condensed-summary-lines" in styles


def test_reidentify_batch_stage_reruns_shotml_and_refreshes_automatic_assignment(monkeypatch) -> None:
    controller = ProjectController()
    controller.project.scoring.match_type = "uspsa"
    controller.project.scoring.competitor_name = "Ada"
    controller._practiscore_source_path = Path("scores.csv")
    first = controller.create_stage("First")
    first.primary_media = VideoAsset(path="first.mp4")
    first.analysis.beep_time_ms_primary = 0
    first.analysis.shots = [ShotEvent(time_ms=9_000)]
    first.assignment = StageAssignment(stage_number=1, stage_name="One", official_seconds=9.0)
    controller._sync_active_stage_to_project()
    second = controller.create_stage("Second")
    second.primary_media = VideoAsset(path="second.mp4")
    second.analysis.beep_time_ms_primary = 0
    second.analysis.shots = [ShotEvent(time_ms=9_000)]
    second.assignment = StageAssignment(stage_number=2, stage_name="Two", official_seconds=12.0)
    controller._sync_active_stage_to_project()
    controller.project.batch_import_result = {"stage_ids": [first.id, second.id]}

    def fake_analysis() -> None:
        assert controller.project.active_stage_id == first.id
        controller.project.analysis.beep_time_ms_primary = 0
        controller.project.analysis.shots = [ShotEvent(time_ms=12_000)]

    def stage_import(number: int, name: str, seconds: float) -> PractiScoreStageImport:
        return PractiScoreStageImport(
            ruleset="uspsa",
            manual_penalties=0.0,
            penalty_counts={},
            imported_stage=ImportedStageScore(
                match_type="uspsa",
                competitor_name="Ada",
                stage_number=number,
                stage_name=name,
                raw_seconds=seconds,
            ),
        )

    monkeypatch.setattr(controller, "analyze_primary", fake_analysis)
    monkeypatch.setattr(controller, "_refresh_practiscore_comparison_for_active_stage", lambda: None)
    monkeypatch.setattr(
        controller_module,
        "import_practiscore_competitor_stages",
        lambda *_args, **_kwargs: [stage_import(1, "One", 9.0), stage_import(2, "Two", 12.0)],
    )

    controller.reidentify_batch_stage(first.id)

    assert first.assignment is not None
    assert first.assignment.stage_number == 2
    assert first.assignment.observed_ms == 12_000
    assert controller.project.batch_import_result["rows"]


def test_reidentify_batch_stage_preserves_manual_override() -> None:
    controller = ProjectController()
    stage = controller.create_stage("Manual")
    stage.assignment = StageAssignment(override_flag=True)

    with pytest.raises(ValueError, match="Reset the manual assignment"):
        controller.reidentify_batch_stage(stage.id)
