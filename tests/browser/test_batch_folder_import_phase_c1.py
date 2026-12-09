from __future__ import annotations

from pathlib import Path

from splitshot.browser import server as browser_server_module
from splitshot.domain.models import Project, project_from_dict, project_to_dict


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


def test_media_pane_renders_editable_batch_results() -> None:
    source = Path("src/splitshot/browser/static/panes/media-pane.js").read_text()
    assert "Import Results" in source
    assert "Missing Videos" in source
    assert "Repeated Assignments" in source
    assert "/api/media/folder/correct" in source
