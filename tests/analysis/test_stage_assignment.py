import pytest

from splitshot.analysis.stage_assignment import assign_stages, rank_candidates
from splitshot.domain.models import StageCandidate, TimingEvidence


def _candidate(number: int, seconds: float) -> StageCandidate:
    return StageCandidate(number, f"Stage {number}", seconds, "raw_seconds")


def test_assignment_is_global_and_deterministic_for_reordered_paths() -> None:
    candidates = [_candidate(1, 10.0), _candidate(2, 11.0)]
    evidence = [TimingEvidence("z.mp4", 10_800), TimingEvidence("a.mp4", 10_100)]
    result = assign_stages(evidence, candidates)
    assert [(item.timing_evidence.source_path, item.stage_number) for item in result.assignments] == [
        ("a.mp4", 1), ("z.mp4", 2)
    ]
    assert result.missing_stage_numbers == []


def test_assignment_uses_official_stage_columns_not_rank_positions() -> None:
    result = assign_stages(
        [TimingEvidence("first.mp4", 12_000), TimingEvidence("second.mp4", 9_000)],
        [_candidate(1, 9.0), _candidate(2, 12.0)],
    )

    assert [(item.timing_evidence.source_path, item.stage_number) for item in result.assignments] == [
        ("first.mp4", 2),
        ("second.mp4", 1),
    ]


def test_assignment_records_missing_and_repeated_stages() -> None:
    result = assign_stages(
        [TimingEvidence("a.mp4", 10_000), TimingEvidence("b.mp4", 10_100), TimingEvidence("c.mp4", 20_000)],
        [_candidate(1, 10.0), _candidate(2, 20.0)],
    )
    assert len(result.assignments) == 3
    assert result.missing_stage_numbers == []
    assert result.repeated_stage_numbers == [1]


def test_rankings_explain_detector_and_retry_penalties() -> None:
    ranking = rank_candidates(
        TimingEvidence("a.mp4", 10_000, detector_quality=0.5, final_shot_anchor_delta_ms=200, retry_count=2),
        [_candidate(1, 10.0)],
    )[0]
    assert ranking.timing_delta_seconds == 0
    assert ranking.quality_penalty == 0.5
    assert ranking.anchor_penalty == 0.2
    assert ranking.retry_penalty == 0.1
    assert ranking.cost == pytest.approx(0.8)
