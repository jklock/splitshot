"""Plan or run a complete SplitShot match intake outside the application UI."""

from __future__ import annotations

import argparse
import json
from copy import deepcopy
from pathlib import Path
from typing import Any

MEDIA_EXTENSIONS = {".avi", ".m2ts", ".m4v", ".mkv", ".mov", ".mp4", ".mpeg", ".mpg", ".mts", ".webm", ".wmv"}
MANAGED_PROJECT_DIRS = {"CSV", "Input", "IntroOutro", "Markers", "Output"}


def supported_media(folder: Path) -> list[Path]:
    return sorted(
        (
            path
            for path in folder.rglob("*")
            if path.is_file()
            and path.suffix.lower() in MEDIA_EXTENSIONS
            and not any(parent.name in MANAGED_PROJECT_DIRS for parent in path.relative_to(folder).parents)
        ),
        key=lambda path: path.relative_to(folder).as_posix().casefold(),
    )


def load_defaults(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise TypeError("Defaults must be a JSON object.")
    return payload


def build_plan(footage_dir: Path, practiscore: Path, defaults: dict[str, Any]) -> dict[str, Any]:
    if not footage_dir.is_dir():
        raise ValueError(f"Footage directory does not exist: {footage_dir}")
    if not practiscore.is_file():
        raise ValueError(f"PractiScore CSV does not exist: {practiscore}")
    videos = supported_media(footage_dir)
    if not videos:
        raise ValueError(f"No supported video files found in: {footage_dir}")
    context = defaults.get("practiscore_context") or {}
    missing = [key for key in ("match_type", "competitor_name") if not str(context.get(key) or "").strip()]
    return {
        "footage_dir": str(footage_dir.resolve()),
        "practiscore_csv": str(practiscore.resolve()),
        "video_count": len(videos),
        "videos": [str(path.resolve()) for path in videos],
        "context": context,
        "ready_to_apply": not missing,
        "blockers": ([f"defaults.practiscore_context.{key} is required" for key in missing]),
    }


def run_match(plan: dict[str, Any], project_path: Path, defaults: dict[str, Any], render: bool) -> dict[str, Any]:
    from splitshot.ui.controller import ProjectController

    controller = ProjectController()
    captured_project_defaults = defaults.get("project_defaults")
    if captured_project_defaults:
        if not isinstance(captured_project_defaults, dict):
            raise ValueError("project_defaults must be an object.")
        controller.settings.project_defaults = deepcopy(captured_project_defaults)
    settings_defaults = defaults.get("settings_defaults")
    if settings_defaults:
        if not isinstance(settings_defaults, dict):
            raise ValueError("settings_defaults must be an object.")
        controller.set_settings_defaults(settings_defaults)
    template_name = str(defaults.get("settings_template") or "").strip()
    if template_name:
        controller.select_settings_template(template_name)

    controller.new_project()
    controller.save_project(str(project_path))
    context = plan["context"]
    controller.set_practiscore_context(
        match_type=str(context["match_type"]),
        competitor_name=str(context["competitor_name"]),
        competitor_place=context.get("competitor_place"),
    )
    controller.prepare_practiscore_batch_import(plan["practiscore_csv"])
    result = controller.import_stage_folder(plan["videos"])
    controller.save_project()
    blockers = list(result.get("failures") or [])
    blockers.extend({"missing_stage_numbers": values} for values in [result.get("missing_stage_numbers")] if values)
    blockers.extend({"repeated_stage_numbers": values} for values in [result.get("repeated_stage_numbers")] if values)
    if render and blockers:
        raise RuntimeError("Refusing render until assignment blockers are corrected: " + json.dumps(blockers))
    if render:
        controller.process_queue()
        controller.save_project()
    return {"project": str(controller.project_path), "batch_result": result, "rendered": render, "blockers": blockers}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--footage-dir", required=True, type=Path)
    parser.add_argument("--practiscore", required=True, type=Path)
    parser.add_argument("--defaults", required=True, type=Path)
    parser.add_argument("--project", type=Path, help="Target .ssproj directory; required with --apply.")
    parser.add_argument("--report", type=Path, help="Write JSON evidence report.")
    parser.add_argument("--apply", action="store_true", help="Create the project and import media.")
    parser.add_argument("--render", action="store_true", help="Render queued stages after a blocker-free import; requires --apply.")
    args = parser.parse_args()
    if args.render and not args.apply:
        parser.error("--render requires --apply")
    if args.apply and args.project is None:
        parser.error("--project is required with --apply")
    defaults = load_defaults(args.defaults)
    plan = build_plan(args.footage_dir, args.practiscore, defaults)
    if not plan["ready_to_apply"]:
        print(json.dumps(plan, indent=2))
        return 2
    report: dict[str, Any] = {"plan": plan, "applied": False}
    if args.apply:
        report.update(run_match(plan, args.project, defaults, args.render))
        report["applied"] = True
    encoded = json.dumps(report, indent=2)
    print(encoded)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(encoded + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
