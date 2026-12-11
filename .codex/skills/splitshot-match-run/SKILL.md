---
name: splitshot-match-run
description: Plan and execute a complete SplitShot match intake from a footage folder and PractiScore CSV using reusable defaults. Use for user-authorized match processing, not application feature work.
---

Use `scripts/operations/run_match.py` as the external orchestration entrypoint.

1. Copy `config/match-run.defaults.example.json` to a user-managed defaults file and set the competitor, match defaults, and optional saved settings-template name.
2. First run without `--apply`; inspect the JSON plan and resolve missing context.
3. Run with `--apply --project <project.ssproj>` only after the user has authorized that exact project/output location. The command imports the CSV, applies defaults, runs ShotML, assigns footage to official stages, queues stages, and writes an evidence report.
4. Add `--render` only when the report has no failures, missing stages, or repeated assignments. Do not render through assignment ambiguity.
5. Inspect the report, per-stage assignment evidence, export logs, and sampled rendered output before declaring completion.

Treat footage and PractiScore sources as read-only. Do not delete, rename, or move them. The command writes only to the explicit project, output, and report targets.
