"""Combine algorithm scores into an overall forgery score + decision."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, List

from ..schemas import (
    AlgorithmName,
    AlgorithmResultDTO,
    AlgorithmStatus,
    ForgeryDecision,
)


CLASSICAL_ALGOS = frozenset({
    AlgorithmName.ORB,
    AlgorithmName.AKAZE,
    AlgorithmName.SIFT,
    AlgorithmName.SURF,
})

AI_ALGOS = frozenset({
    AlgorithmName.CNN,
    AlgorithmName.LSTM,
})


@dataclass(frozen=True)
class ScoreSummary:
    """Result of combining algorithm scores."""

    overall_score: float
    decision: ForgeryDecision


class ScoreService:
    """Computes the overall score and decision from algorithm results."""

    def combine(self, results: Iterable[AlgorithmResultDTO]) -> ScoreSummary:
        usable: List[AlgorithmResultDTO] = [
            result
            for result in results
            if result.status in (AlgorithmStatus.COMPLETED.value, AlgorithmStatus.FALLBACK.value)
            and result.score is not None
        ]

        if not usable:
            return ScoreSummary(overall_score=0.0, decision=ForgeryDecision.AUTHENTIC)

        classical_scores: List[float] = []
        ai_scores: List[float] = []
        all_scores: List[float] = []

        for item in usable:
            score = float(item.score)
            all_scores.append(score)
            try:
                algo = AlgorithmName(item.name)
            except ValueError:
                continue
            if algo in CLASSICAL_ALGOS:
                classical_scores.append(score)
            elif algo in AI_ALGOS:
                ai_scores.append(score)

        classical_avg = (
            sum(classical_scores) / len(classical_scores) if classical_scores else 0.0
        )
        ai_avg = sum(ai_scores) / len(ai_scores) if ai_scores else 0.0
        max_signal = max(all_scores) if all_scores else 0.0

        overall = 0.60 * classical_avg + 0.25 * ai_avg + 0.15 * max_signal

        classical_above_60 = sum(1 for s in classical_scores if s >= 60.0)
        classical_above_80 = sum(1 for s in classical_scores if s >= 80.0)

        if classical_above_60 >= 2:
            overall = max(overall, classical_avg)

        if classical_above_80 >= 1 and classical_above_60 >= 2:
            overall = max(overall, 70.0)

        overall = max(0.0, min(100.0, overall))

        # Strict false-positive guards
        max_classical = max(classical_scores) if classical_scores else 0.0
        num_classical_above_60 = sum(1 for s in classical_scores if s >= 60.0)
        num_classical_above_70 = sum(1 for s in classical_scores if s >= 70.0)
        num_classical_above_75 = sum(1 for s in classical_scores if s >= 75.0)

        # Rule 1:
        if num_classical_above_70 < 2 and ai_avg < 40.0:
            overall = min(overall, 55.0)

        # Rule 2:
        if num_classical_above_75 < 2 and max_classical < 85.0:
            overall = min(overall, 74.0)

        # Rule 3:
        # Check for strong block copy-move dominant cluster in classical details
        strong_block_copymove = False
        for item in usable:
            if item.details:
                import re
                size_match = re.search(r"dominant cluster size:\s*(\d+)", item.details)
                score_match = re.search(r"block copy-move score\s*(\d+(?:\.\d+)?)", item.details)
                if size_match and score_match:
                    cluster_size = int(size_match.group(1))
                    cm_score = float(score_match.group(1))
                    if cluster_size >= 30 and cm_score >= 50.0:
                        strong_block_copymove = True
                        break
                elif score_match:
                    cm_score = float(score_match.group(1))
                    if cm_score >= 55.0:
                        strong_block_copymove = True
                        break

        # Check if one classical score is >= 85 and another classical score is >= 60
        has_one_85_one_60 = False
        if len(classical_scores) >= 2:
            sorted_classical = sorted(classical_scores, reverse=True)
            if sorted_classical[0] >= 85.0 and sorted_classical[1] >= 60.0:
                has_one_85_one_60 = True

        # Only allow Likely Manipulated if:
        # overall_score >= 75 AND (
        #     num_classical_above_70 >= 2
        #     OR one classical score >= 85 and another classical score >= 60
        #     OR strong block copy-move dominant cluster exists
        # )
        # Otherwise cap overall_score to 74.
        if overall >= 75.0:
            allowed_likely = (
                num_classical_above_70 >= 2
                or has_one_85_one_60
                or strong_block_copymove
            )
            if not allowed_likely:
                overall = 74.0

        return ScoreSummary(
            overall_score=round(overall, 2),
            decision=decision_for(overall),
        )


def decision_for(score: float) -> ForgeryDecision:
    if score < 40.0:
        return ForgeryDecision.AUTHENTIC
    if score < 75.0:
        return ForgeryDecision.SUSPICIOUS
    return ForgeryDecision.MANIPULATED


def get_score_service() -> ScoreService:
    return ScoreService()
