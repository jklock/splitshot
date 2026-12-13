from __future__ import annotations

import csv
from pathlib import Path

import pytest

from splitshot.scoring.practiscore import (
    describe_practiscore_file,
    import_practiscore_competitor_stages,
    import_practiscore_stage,
    infer_practiscore_context,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
EXAMPLES_DIR = REPO_ROOT / "example_data"


def _changed_place_idpa_results(tmp_path: Path) -> Path:
    source = (EXAMPLES_DIR / "IDPA" / "IDPA.csv").read_text(encoding="utf-8")
    source = source.replace(
        "4,CO,UN,Klockenkemper,John,A1035577,,1,1,0,,83.01,11,1,1,,,,14.55,1,,,,,,,29.83,5,1,,,,,,18.62,5,,,,,,,20.01,,,1,,,,",
        "6,CO,UN,Klockenkemper,John,A1035577,,1,1,0,,83.01,11,1,1,,,,14.55,1,,,,,,,20.57,5,1,,,,,,18.62,5,,,,,,,20.01,,,1,,,,",
    )
    source = source.replace(
        "8,PCC,NV,Brown,Ben,A598326,,1,1,0,,88.21,15,,,,,,19.21,7,,,,,,,32.95,4,,,,,,,15.32,2,,,,,,,20.73,2,,,,,,",
        ",PCC,NV,Brown,Ben,A598326,,1,0,1,,88.21,15,,,,,,19.21,7,,,,,,,32.95,4,,,,,,,15.32,2,,,,,,,20.73,2,,,,,,",
    )
    path = tmp_path / "thursday-night.csv"
    path.write_text(source, encoding="utf-8")
    return path


def test_infer_practiscore_context_from_idpa_csv() -> None:
    result = infer_practiscore_context(EXAMPLES_DIR / "IDPA" / "IDPA.csv")

    assert result.match_type == "idpa"
    assert result.stage_number == 1
    assert result.competitor_name == "Jeff Graff"
    assert result.competitor_place == 1


def test_infer_practiscore_context_from_uspsa_report_text() -> None:
    result = infer_practiscore_context(EXAMPLES_DIR / "USPSA" / "report.txt")

    assert result.match_type == "uspsa"
    assert result.stage_number == 1
    assert result.competitor_name == "Ben Rice"
    assert result.competitor_place == 1


def test_infer_practiscore_context_rejects_stage_zero() -> None:
    with pytest.raises(ValueError, match="Stage number must be 1 or greater"):
        infer_practiscore_context(EXAMPLES_DIR / "IDPA" / "IDPA.csv", stage_number=0)


def test_describe_practiscore_file_lists_idpa_stage_and_competitor_options() -> None:
    result = describe_practiscore_file(EXAMPLES_DIR / "IDPA" / "IDPA.csv")

    assert result.source_name == "IDPA.csv"
    assert result.match_type == "idpa"
    assert result.stage_numbers == [1, 2, 3, 4]
    assert [stage.name for stage in result.stages] == [
        "Stage 1",
        "Stage 2",
        "Stage 3",
        "Stage 4",
    ]
    assert result.competitors[0].name == "Jeff Graff"
    assert result.competitors[0].place == 1
    assert any(
        option.name == "John Klockenkemper" and option.place == 4 for option in result.competitors
    )


def test_describe_practiscore_file_lists_hit_factor_stage_and_competitor_options() -> None:
    result = describe_practiscore_file(EXAMPLES_DIR / "USPSA" / "report.txt")

    assert result.source_name == "report.txt"
    assert result.match_type == "uspsa"
    assert result.stage_numbers == [1, 2, 3, 4, 5, 6]
    assert result.stages[0].name == "Stage 1 Swangin’"
    assert result.stages[0].metadata["Minimum Rounds"] == "25"
    assert result.match_metadata["Match name"] == "WSRC USPSA Apr 15, 2023"
    assert result.competitors[0].name == "Ben Rice"
    assert result.competitors[0].place == 1
    assert any(
        option.name == "Stephen Lutman" and option.place == 1 for option in result.competitors
    )


def test_import_idpa_stage_results_from_csv() -> None:
    result = import_practiscore_stage(
        EXAMPLES_DIR / "IDPA" / "IDPA.csv",
        match_type="idpa",
        stage_number=2,
        competitor_name="John Klockenkemper",
        competitor_place=4,
        source_name="IDPA.csv",
    )

    assert result.ruleset == "idpa_time_plus"
    assert result.manual_penalties == 0.0
    assert result.penalty_counts == {"non_threats": 1.0}
    assert result.imported_stage.source_name == "IDPA.csv"
    assert result.imported_stage.match_type == "idpa"
    assert result.imported_stage.competitor_name == "John Klockenkemper"
    assert result.imported_stage.competitor_place == 4
    assert result.imported_stage.stage_number == 2
    assert result.imported_stage.classification == "UN"
    assert result.imported_stage.division == "CO"
    assert result.imported_stage.raw_seconds == 19.83
    assert result.imported_stage.aggregate_points == 5.0
    assert result.imported_stage.final_time == 29.83
    assert result.imported_stage.score_counts == {"Points Down": 5.0, "Non-Threat": 1.0}
    assert result.imported_stage.match_final_time == 83.01
    assert result.imported_stage.match_points_down == 11.0
    assert result.imported_stage.match_penalties == 2.0
    assert result.imported_stage.match_stage_count == 4
    assert result.imported_stage.match_penalty_counts == {
        "non_threats": 1.0,
        "procedural_errors": 1.0,
    }
    assert result.imported_stage.competitor_metadata["IDPA ID"] == "A1035577"
    assert result.imported_stage.result_metadata["Stage 2 Time"] == "29.83"


def test_import_idpa_stage_time_is_authoritative_final_time() -> None:
    result = import_practiscore_stage(
        EXAMPLES_DIR / "IDPA" / "IDPA.csv",
        match_type="idpa",
        stage_number=1,
        competitor_name="John Klockenkemper",
        competitor_place=4,
        source_name="IDPA.csv",
    )

    assert result.imported_stage.stage_number == 1
    assert result.imported_stage.raw_seconds == 13.55
    assert result.imported_stage.final_time == 14.55
    assert result.imported_stage.aggregate_points == 1.0
    assert result.penalty_counts == {}
    assert result.imported_stage.score_counts == {"Points Down": 1.0}


def test_batch_import_skips_official_stages_without_competitor_time(tmp_path: Path) -> None:
    source_path = EXAMPLES_DIR / "IDPA" / "IDPA.csv"
    with source_path.open(newline="", encoding="utf-8-sig") as source:
        reader = csv.DictReader(source)
        fieldnames = list(reader.fieldnames or [])
        rows = list(reader)

    competitor = next(row for row in rows if row["First Name"] == "John" and row["Last Name"] == "Klockenkemper")
    competitor["Stage 4 Time"] = ""
    partial_path = tmp_path / "partial-footage.csv"
    with partial_path.open("w", newline="", encoding="utf-8") as partial:
        writer = csv.DictWriter(partial, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    with pytest.raises(ValueError, match="Stage 4 Time is missing"):
        import_practiscore_competitor_stages(
            partial_path, "idpa", "John Klockenkemper", competitor_place=4
        )

    imports = import_practiscore_competitor_stages(
        partial_path,
        "idpa",
        "John Klockenkemper",
        competitor_place=4,
        allow_missing_stage_times=True,
    )

    assert [item.imported_stage.stage_number for item in imports] == [1, 2, 3]


def test_idpa_stage_comparison_includes_every_spreadsheet_penalty_type(tmp_path: Path) -> None:
    source_path = EXAMPLES_DIR / "IDPA" / "IDPA.csv"
    with source_path.open(newline="", encoding="utf-8-sig") as source:
        reader = csv.DictReader(source)
        fieldnames = list(reader.fieldnames or [])
        rows = list(reader)

    jeff = next(row for row in rows if row["First Name"] == "Jeff" and row["Last Name"] == "Graff")
    jeff.update(
        {
            "Stage 2 Time": "10",
            "Stage 2 PD": "1",
            "Stage 2 Hits on Non-Threat": "",
            "Stage 2 Procedural Error": "",
            "Stage 2 Failure to Do Right": "1",
            "Stage 2 Flagrant": "1",
            "Stage 2 Finger PE": "1",
        }
    )
    changed_path = tmp_path / "all-idpa-penalties.csv"
    with changed_path.open("w", newline="", encoding="utf-8") as changed:
        writer = csv.DictWriter(changed, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    result = import_practiscore_stage(
        changed_path,
        match_type="idpa",
        stage_number=2,
        competitor_name="John Klockenkemper",
        competitor_place=4,
        source_name=changed_path.name,
    )

    comparison = next(row for row in result.comparison_competitors if row.name == "Jeff Graff")
    assert comparison.raw_seconds == 0.0
    assert comparison.final_time == 10.0


def test_import_uspsa_stage_results_from_report_text() -> None:
    result = import_practiscore_stage(
        EXAMPLES_DIR / "USPSA" / "report.txt",
        match_type="uspsa",
        stage_number=1,
        competitor_name="Lutman, Stephen",
        competitor_place=1,
        source_name="report.txt",
    )

    assert result.ruleset == "uspsa_minor"
    assert result.manual_penalties == 0.0
    assert result.penalty_counts == {}
    assert result.imported_stage.source_name == "report.txt"
    assert result.imported_stage.match_type == "uspsa"
    assert result.imported_stage.competitor_name == "Stephen Lutman"
    assert result.imported_stage.competitor_place == 1
    assert result.imported_stage.stage_number == 1
    assert result.imported_stage.stage_name == "Stage 1 Swangin’"
    assert result.imported_stage.division == "Limited"
    assert result.imported_stage.classification == "M"
    assert result.imported_stage.power_factor == "Minor"
    assert result.imported_stage.raw_seconds == 23.24
    assert result.imported_stage.aggregate_points == 101.0
    assert result.imported_stage.total_points == 101.0
    assert result.imported_stage.shot_penalties == 0.0
    assert result.imported_stage.hit_factor == 4.346
    report_competitor_count = len(
        describe_practiscore_file(EXAMPLES_DIR / "USPSA" / "report.txt").competitors
    )
    assert len(result.comparison_competitors) == report_competitor_count - 1
    assert result.imported_stage.stage_points == 125.0
    assert result.imported_stage.stage_place == 1
    assert result.imported_stage.score_counts == {"A": 15.0, "C": 8.0, "D": 2.0}
    assert result.imported_stage.match_metadata["Club Code"] == "IL13"
    assert result.imported_stage.stage_metadata["ScoringType"] == "Comstock"
    assert result.imported_stage.competitor_metadata["USPSA"] == "A78694"
    assert result.imported_stage.result_metadata["Stage Place"] == "1"


def test_describe_practiscore_file_handles_idpa_dnf_place_rows(tmp_path: Path) -> None:
    result = describe_practiscore_file(
        _changed_place_idpa_results(tmp_path), source_name="thursday-night.csv"
    )

    assert result.source_name == "thursday-night.csv"
    assert result.match_type == "idpa"
    assert result.stage_numbers == [1, 2, 3, 4]
    assert any(
        option.name == "John Klockenkemper" and option.place == 6 for option in result.competitors
    )
    assert any(option.name == "Ben Brown" and option.place is None for option in result.competitors)


def test_infer_practiscore_context_falls_back_to_name_when_place_changes(tmp_path: Path) -> None:
    result = infer_practiscore_context(
        _changed_place_idpa_results(tmp_path),
        match_type="idpa",
        stage_number=2,
        competitor_name="John Klockenkemper",
        competitor_place=4,
    )

    assert result.match_type == "idpa"
    assert result.stage_number == 2
    assert result.competitor_name == "John Klockenkemper"
    assert result.competitor_place == 6
