"""Extract reusable SplitShot defaults from an approved project.json."""

from __future__ import annotations

import argparse
import json
from copy import deepcopy
from pathlib import Path


def clean_export(value: dict) -> dict:
    value = deepcopy(value)
    for key in ("output_path", "last_log", "last_error"):
        value.pop(key, None)
    return value


def clean_clip(value: dict) -> dict:
    value = deepcopy(value)
    asset = value.get("asset")
    if isinstance(asset, dict):
        for key in ("duration_ms", "width", "height", "fps", "audio_sample_rate"):
            asset.pop(key, None)
    return value


def profile_from_project(project: dict) -> dict:
    analysis = project.get("analysis") if isinstance(project.get("analysis"), dict) else {}
    scoring = project.get("scoring") if isinstance(project.get("scoring"), dict) else {}
    return {
        "profile_schema_version": 1,
        "source_project_schema_version": project.get("schema_version"),
        "project_defaults": {
            "overlay": deepcopy(project.get("overlay", {})),
            "merge": deepcopy(project.get("merge", {})),
            "export": clean_export(project.get("export", {})),
            "queue_settings": deepcopy(project.get("queue_settings", {})),
            "combined_export_settings": deepcopy(project.get("combined_export_settings", {})),
            "intro_clip": clean_clip(project.get("intro_clip", {})),
            "outro_clip": clean_clip(project.get("outro_clip", {})),
            "popup_template": deepcopy(project.get("popup_template", {})),
            "trim_keep_before_beep_s": project.get("trim_keep_before_beep_s"),
            "trim_keep_after_last_shot_s": project.get("trim_keep_after_last_shot_s"),
            "shotml_settings": deepcopy(analysis.get("shotml_settings", {})),
            "detection_threshold": analysis.get("detection_threshold"),
            "scoring": {
                key: deepcopy(scoring.get(key))
                for key in ("enabled", "ruleset", "match_type", "point_map")
                if key in scoring
            },
            "ui_state": deepcopy(project.get("ui_state", {})),
        },
        "practiscore_context": {
            "match_type": scoring.get("match_type", ""),
            "competitor_name": scoring.get("competitor_name", ""),
            "competitor_place": scoring.get("competitor_place"),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True, type=Path, help=".ssproj directory or project.json")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    project_file = args.project / "project.json" if args.project.is_dir() else args.project
    payload = json.loads(project_file.read_text(encoding="utf-8"))
    profile = profile_from_project(payload)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(profile, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"source": str(project_file), "profile": str(args.output), "sections": sorted(profile["project_defaults"])}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
