"""Decision Scorer evaluating technical quality, complexity, goal alignment, and constraints."""

from .decision_models import DecisionContext, DecisionScore


class DecisionScorer:
    """Calculates personalized multidimensional fit scores for decisions."""

    def score(
        self,
        context: DecisionContext,
        is_heavy_infrastructure: bool = False,
        is_bootstrap_friendly: bool = True,
        is_fast_to_ship: bool = True,
    ) -> DecisionScore:
        """
        Evaluate and compute Personal Fit Score for an architecture/strategic choice.
        """
        query_lower = context.query.lower()

        # Heuristic assessment based on query keywords if not explicitly passed
        if any(w in query_lower for w in ["kubernetes", "k8s", "microservices", "distributed", "kafka"]):
            is_heavy_infrastructure = True
            is_bootstrap_friendly = False
            is_fast_to_ship = False

        if is_heavy_infrastructure:
            technical_quality = 0.90
            cost_efficiency = 0.30
            complexity = 0.85  # High unnecessary complexity for solo/early-stage
            time_required = 0.80
            goal_alignment = 0.40  # Conflicts with rapid iteration goals
            constraint_fit = 0.30  # Conflicts with solo developer / zero budget
        elif is_bootstrap_friendly and is_fast_to_ship:
            technical_quality = 0.85
            cost_efficiency = 0.95
            complexity = 0.20  # Simple & maintainable
            time_required = 0.25  # Fast to ship
            goal_alignment = 0.95  # Aligns with rapid MVP & developer velocity
            constraint_fit = 0.95  # Perfect fit for M1 Mac + solo dev
        else:
            technical_quality = 0.80
            cost_efficiency = 0.70
            complexity = 0.50
            time_required = 0.50
            goal_alignment = 0.75
            constraint_fit = 0.75

        return DecisionScore.calculate(
            technical_quality=technical_quality,
            cost_efficiency=cost_efficiency,
            complexity=complexity,
            time_required=time_required,
            goal_alignment=goal_alignment,
            constraint_fit=constraint_fit,
        )
