"""Decision Journaling & Outcome Evaluation Engine."""

from datetime import datetime, timezone
import logging
import uuid
from typing import Any, Dict, List, Optional
from ..memory.database import DatabaseManager
from .models import (
    Decision,
    DecisionImpact,
    DecisionQualityEvaluation,
    DecisionStatus,
    DecisionVerdict,
)

logger = logging.getLogger("raj.life.decisions")


class DecisionEngine:
    """Orchestrates structured decision capture, calibration scoring, and retrospective outcome reviews."""

    def __init__(self, db: DatabaseManager):
        self.db = db

    async def capture_decision(
        self,
        title: str,
        context: str,
        options: Optional[List[str]] = None,
        chosen_option: Optional[str] = None,
        rationale: str = "",
        confidence: float = 0.85,
        impact_level: DecisionImpact = DecisionImpact.MEDIUM,
        expected_outcome: Optional[str] = None,
        review_date: Optional[str] = None,
        tags: Optional[List[str]] = None,
        decision_id: Optional[str] = None,
    ) -> Decision:
        """Capture a strategic or tactical decision with explicit options and rationale."""
        dec_id = decision_id or f"dec_{uuid.uuid4().hex[:8]}"
        status = DecisionStatus.DECIDED if chosen_option else DecisionStatus.EVALUATING

        decision = Decision(
            id=dec_id,
            title=title,
            context=context,
            options=options or [],
            chosen_option=chosen_option,
            rationale=rationale,
            confidence=confidence,
            impact_level=impact_level,
            status=status,
            expected_outcome=expected_outcome,
            review_date=review_date,
            tags=tags or [],
            created_at=datetime.now(timezone.utc).isoformat(),
        )

        await self.db.create_decision(
            decision_id=decision.id,
            title=decision.title,
            context=decision.context,
            options=decision.options,
            chosen_option=decision.chosen_option,
            rationale=decision.rationale,
            confidence=decision.confidence,
            impact_level=decision.impact_level.value,
            status=decision.status.value,
            expected_outcome=decision.expected_outcome,
            tags=decision.tags,
            review_date=decision.review_date,
        )

        logger.info(f"Captured decision [{decision.status.value}]: '{decision.title}' ({decision.id}).")
        return decision

    def calculate_decision_quality(
        self,
        decision: Decision,
        outcome_satisfaction: float,  # 0.0 to 100.0
        lessons: Optional[List[str]] = None,
    ) -> DecisionQualityEvaluation:
        """Evaluate decision quality by separating decision-making process rigor from outcome luck."""
        # 1. Process Rigor Score (0 - 100)
        rigor = 20.0  # Base for capturing decision
        if len(decision.options) >= 2:
            rigor += 30.0  # Evaluated alternative options
        if decision.rationale and len(decision.rationale) >= 20:
            rigor += 30.0  # Documented clear rationale
        if decision.expected_outcome:
            rigor += 20.0  # Stated falsifiable hypothesis

        process_score = min(100.0, rigor)

        # 2. Outcome Satisfaction Score (0 - 100)
        outcome_score = max(0.0, min(100.0, float(outcome_satisfaction)))

        # 3. Calibration Score (Comparing predicted confidence with outcome satisfaction)
        # confidence 0.85 -> 85% expected
        expected_score = decision.confidence * 100.0
        calibration_gap = abs(expected_score - outcome_score)
        calibration_score = max(10.0, 100.0 - (calibration_gap * 0.9))

        # 4. Composite Quality Score: 40% Process, 40% Outcome, 20% Calibration
        composite = (0.40 * process_score) + (0.40 * outcome_score) + (0.20 * calibration_score)
        composite = round(min(100.0, max(10.0, composite)), 1)

        # 5. Determine Verdict
        if process_score >= 70.0 and outcome_score >= 70.0:
            verdict = DecisionVerdict.HIGH_QUALITY_SUCCESS
        elif process_score >= 70.0 and outcome_score < 50.0:
            verdict = DecisionVerdict.PROCESS_SUCCESS_OUTCOME_FAIL
        elif process_score < 50.0 and expected_score >= 80.0 and outcome_score < 50.0:
            verdict = DecisionVerdict.OVERCONFIDENT_FAILURE
        elif process_score >= 50.0 and expected_score <= 50.0 and outcome_score >= 75.0:
            verdict = DecisionVerdict.UNDERCONFIDENT_SUCCESS
        else:
            verdict = DecisionVerdict.MODERATE_QUALITY

        return DecisionQualityEvaluation(
            decision_id=decision.id,
            process_rigor_score=round(process_score, 1),
            outcome_satisfaction_score=round(outcome_score, 1),
            calibration_score=round(calibration_score, 1),
            composite_quality_score=composite,
            verdict=verdict,
            lessons=lessons or [],
        )

    async def review_decision_outcome(
        self,
        decision_id: str,
        actual_outcome: str,
        outcome_satisfaction: float,
        lessons: Optional[List[str]] = None,
        outcome_notes: str = "",
    ) -> Optional[DecisionQualityEvaluation]:
        """Perform retrospective review on a decided item, update DB, and calculate quality metrics."""
        raw = await self.db.get_decision(decision_id)
        if not raw:
            logger.warning(f"Decision '{decision_id}' not found for outcome review.")
            return None

        decision = Decision(**raw)
        evaluation = self.calculate_decision_quality(decision, outcome_satisfaction, lessons)

        await self.db.update_decision(
            decision_id=decision_id,
            status=DecisionStatus.REVIEWED.value,
            actual_outcome=actual_outcome,
            quality_score=evaluation.composite_quality_score,
            lessons=evaluation.lessons,
            outcome_notes=outcome_notes,
        )

        logger.info(
            f"Reviewed decision '{decision.title}' [{evaluation.verdict.value}] "
            f"Quality Score: {evaluation.composite_quality_score}%."
        )
        return evaluation

    async def get_due_decision_reviews(self, target_date: Optional[str] = None) -> List[Decision]:
        """Retrieve all decisions due for retrospective outcome review."""
        date_str = target_date or datetime.now(timezone.utc).strftime("%Y-%m-%d")
        all_decisions = await self.db.list_decisions(limit=100)
        due: List[Decision] = []
        for d in all_decisions:
            if d.get("status") in (DecisionStatus.DECIDED.value, DecisionStatus.EXECUTING.value):
                r_date = d.get("review_date")
                if r_date and r_date <= date_str:
                    due.append(Decision(**d))
        return due
