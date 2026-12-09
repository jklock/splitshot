"""Deterministic, explainable assignment of analyzed videos to official stages."""

from __future__ import annotations

from collections import Counter
from functools import lru_cache

from splitshot.domain.models import (
    StageAssignment,
    StageCandidate,
    StageMatchRanking,
    StageMatchSummary,
    TimingEvidence,
)


def candidate_from_imported_stage(imported_stage) -> StageCandidate:
    """Use raw time for hit-factor rulesets and final time for time-plus scoring."""
    timing_source = "raw_seconds" if imported_stage.raw_seconds is not None else "final_time"
    seconds = imported_stage.raw_seconds
    if seconds is None:
        seconds = imported_stage.final_time
    if seconds is None or imported_stage.stage_number is None:
        raise ValueError("PractiScore stage requires a number and timing value.")
    return StageCandidate(
        stage_number=imported_stage.stage_number,
        stage_name=imported_stage.stage_name,
        official_seconds=float(seconds),
        timing_source=timing_source,
        imported_stage=imported_stage,
    )


def rank_candidates(evidence: TimingEvidence, candidates: list[StageCandidate]) -> list[StageMatchRanking]:
    observed_seconds = evidence.observed_ms / 1000.0
    quality_penalty = max(0.0, 1.0 - min(1.0, evidence.detector_quality))
    anchor_penalty = abs(evidence.final_shot_anchor_delta_ms or 0) / 1000.0
    retry_penalty = max(0, evidence.retry_count) * 0.05
    rankings = [
        StageMatchRanking(
            stage_number=candidate.stage_number,
            stage_name=candidate.stage_name,
            official_seconds=candidate.official_seconds,
            cost=abs(observed_seconds - candidate.official_seconds)
            + quality_penalty
            + anchor_penalty
            + retry_penalty,
            timing_delta_seconds=observed_seconds - candidate.official_seconds,
            quality_penalty=quality_penalty,
            anchor_penalty=anchor_penalty,
            retry_penalty=retry_penalty,
        )
        for candidate in candidates
    ]
    return sorted(rankings, key=lambda item: (item.cost, item.stage_number, item.stage_name))


def assign_stages(
    evidence_by_video: list[TimingEvidence], candidates: list[StageCandidate]
) -> StageMatchSummary:
    """Globally minimize pair cost, preferring distinct stages before repeats.

    Inputs are normalized before solving, so result order and ties never depend on
    filesystem enumeration. Repeats are allowed only when videos outnumber stages.
    """
    if not evidence_by_video:
        return StageMatchSummary()
    if not candidates:
        raise ValueError("At least one official stage candidate is required.")
    videos = sorted(evidence_by_video, key=lambda item: item.source_path.casefold())
    official = sorted(candidates, key=lambda item: (item.stage_number, item.stage_name))
    rankings = [rank_candidates(item, official) for item in videos]
    # Rankings are ordered by preference, while the solver indexes this matrix
    # by official-candidate order. Build the matrix explicitly so a video whose
    # best-ranked candidate is not the first official stage still receives the
    # correct global cost.
    costs = [
        [
            next(ranking.cost for ranking in row if ranking.stage_number == candidate.stage_number)
            for candidate in official
        ]
        for row in rankings
    ]
    video_count, candidate_count = len(videos), len(official)

    @lru_cache(maxsize=None)
    def solve(index: int, used: tuple[int, ...]) -> tuple[float, tuple[int, ...]]:
        if index == video_count:
            return (0.0, ())
        used_counts = list(used)
        choices = range(candidate_count)
        # Preserve one-to-one mappings whenever that remains possible.
        if video_count <= candidate_count:
            choices = (choice for choice in choices if not used_counts[choice])
        best: tuple[float, tuple[int, ...]] | None = None
        for choice in choices:
            next_used = used_counts.copy()
            repeat_penalty = 0.0 if next_used[choice] == 0 else 1000.0
            next_used[choice] += 1
            remaining_cost, remaining_choices = solve(index + 1, tuple(next_used))
            result = (costs[index][choice] + repeat_penalty + remaining_cost, (choice, *remaining_choices))
            if best is None or result < best:
                best = result
        assert best is not None
        return best

    _total, chosen = solve(0, (0,) * candidate_count)
    assignments: list[StageAssignment] = []
    for evidence, row, chosen_index in zip(videos, rankings, chosen, strict=True):
        selected = next(item for item in row if item.stage_number == official[chosen_index].stage_number)
        runner_up = next((item for item in row if item.stage_number != selected.stage_number), None)
        confidence = max(0.0, min(1.0, 1.0 - selected.cost / max(1.0, selected.official_seconds)))
        assignments.append(StageAssignment(
            observed_ms=evidence.observed_ms,
            official_seconds=selected.official_seconds,
            stage_number=selected.stage_number,
            stage_name=selected.stage_name,
            absolute_delta_seconds=abs(selected.timing_delta_seconds),
            confidence=confidence,
            rankings=row,
            runner_up_stage_number=runner_up.stage_number if runner_up else None,
            timing_evidence=evidence,
        ))
    counts = Counter(item.stage_number for item in assignments)
    return StageMatchSummary(
        assignments=assignments,
        missing_stage_numbers=[item.stage_number for item in official if not counts[item.stage_number]],
        repeated_stage_numbers=sorted(number for number, count in counts.items() if count > 1 and number is not None),
    )
