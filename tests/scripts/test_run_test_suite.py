from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUNNER = ROOT / "scripts" / "testing" / "run_test_suite.py"


def run_runner(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(RUNNER), *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )


def test_runner_lists_available_suites_as_json() -> None:
    result = run_runner("--list", "--format", "json")

    assert result.returncode == 0
    payload = json.loads(result.stdout)
    suite_names = [suite["name"] for suite in payload["suites"]]
    assert "analysis" in suite_names
    assert "browser" in suite_names
    assert "domain" in suite_names
    assert "electron" in suite_names
    assert "scripts" in suite_names


def test_runner_default_plan_includes_domain_and_electron() -> None:
    result = run_runner("--mode", "all-together", "--format", "json", "--dry-run")

    assert result.returncode == 0
    payload = json.loads(result.stdout)
    targets = set(payload["runs"][0]["targets"])
    assert "tests/domain" in targets
    assert "tests/electron" in targets


def test_runner_dry_run_expands_browser_suite_one_by_one_as_json() -> None:
    result = run_runner(
        "--suite", "browser", "--mode", "one-by-one", "--format", "json", "--dry-run"
    )

    assert result.returncode == 0
    payload = json.loads(result.stdout)
    assert payload["summary"]["dry_run"] is True
    expected_targets = {
        ("tests/browser/test_action_control_single_interaction_audit.py",),
        ("tests/browser/test_batch_folder_import_phase_c1.py",),
        ("tests/browser/test_browser_control.py",),
        ("tests/browser/test_browser_control_coverage_matrix.py",),
        ("tests/browser/test_browser_control_inventory_audit.py",),
        ("tests/browser/test_browser_full_app_e2e.py",),
        ("tests/browser/test_browser_interactions.py",),
        ("tests/browser/test_browser_rail_layout.py",),
        ("tests/browser/test_browser_remaining_controls_e2e.py",),
        ("tests/browser/test_browser_static_ui.py",),
        ("tests/browser/test_competition_comparison.py",),
        ("tests/browser/test_compose_layout_actual.py",),
        ("tests/browser/test_compose_pane_qa.py",),
        ("tests/browser/test_export_pipeline_actual.py",),
        ("tests/browser/test_full_interaction_persistence_audit.py",),
        ("tests/browser/test_markers_video_actual.py",),
        ("tests/browser/test_media_pane_qa.py",),
        ("tests/browser/test_merge_export_contracts.py",),
        ("tests/browser/test_merge_preview_actual.py",),
        ("tests/browser/test_metrics_e2e.py",),
        ("tests/browser/test_overlay_review_contracts.py",),
        ("tests/browser/test_overlay_video_actual.py",),
        ("tests/browser/test_pane_function_audit.py",),
        ("tests/browser/test_phase14_corrective.py",),
        ("tests/browser/test_pipeline_integration_e2e.py",),
        ("tests/browser/test_practiscore_session_api.py",),
        ("tests/browser/test_practiscore_sync_controller.py",),
        ("tests/browser/test_project_lifecycle_contracts.py",),
        ("tests/browser/test_queue_membership_actual.py",),
        ("tests/browser/test_queue_pane_qa.py",),
        ("tests/browser/test_scoring_metrics_contracts.py",),
        ("tests/browser/test_secondary_video_sync_actual.py",),
        ("tests/browser/test_settings_defaults_truth_gate.py",),
        ("tests/browser/test_settings_e2e.py",),
        ("tests/browser/test_timing_waveform_contracts.py",),
        ("tests/browser/test_trim_pane_qa.py",),
        ("tests/browser/test_trim_sync_actual.py",),
        ("tests/browser/test_v107_pane_visual_contract.py",),
        ("tests/browser/test_v107_static_ui.py",),
        ("tests/browser/test_value_control_interaction_audit.py",),
        ("tests/browser/test_video_import_actual.py",),
        ("tests/browser/test_video_playback_actual.py",),
        ("tests/browser/test_waveform_qa.py",),
        ("tests/browser/test_waveform_timing_actual.py",),
    }
    assert payload["summary"]["planned"] == len(expected_targets)
    assert payload["summary"]["total_runs"] == len(expected_targets)
    assert {tuple(run["targets"]) for run in payload["runs"]} == expected_targets


def test_runner_dry_run_writes_raw_and_json_output_files(tmp_path: Path) -> None:
    raw_output = tmp_path / "test-plan.raw.txt"
    json_output = tmp_path / "test-plan.json"

    result = run_runner(
        "--suite",
        "cli",
        "--mode",
        "all-together",
        "--dry-run",
        "--raw-output",
        str(raw_output),
        "--json-output",
        str(json_output),
    )

    assert result.returncode == 0
    assert raw_output.is_file()
    assert json_output.is_file()
    assert "tests/cli" in raw_output.read_text(encoding="utf-8")
    payload = json.loads(json_output.read_text(encoding="utf-8"))
    assert payload["summary"]["planned"] == 1
    assert payload["runs"][0]["targets"] == ["tests/cli"]
