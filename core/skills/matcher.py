"""Skill Matcher matching user queries to learned skills."""

import re
from typing import List, Optional, Tuple
from .models import Skill


class SkillMatcher:
    """Matches natural language requests to registered procedural Skills."""

    def __init__(self, confidence_threshold: float = 0.65):
        self.confidence_threshold = confidence_threshold

    def match(self, query: str, skills: List[Skill]) -> Optional[Tuple[Skill, float]]:
        """Find the highest-confidence matching skill for a user prompt."""
        q = query.lower().strip()
        q_words = set(re.findall(r"\w+", q))

        best_skill: Optional[Skill] = None
        best_score: float = 0.0

        for skill in skills:
            score = 0.0

            # 1. Exact match on trigger pattern
            for pattern in skill.trigger_patterns:
                p = pattern.lower().strip()
                if p == q:
                    score = max(score, 1.0)
                elif p in q:
                    score = max(score, 0.90)
                else:
                    # Token overlap check
                    p_words = set(re.findall(r"\w+", p))
                    if p_words and p_words.issubset(q_words):
                        score = max(score, 0.85)
                    elif p_words:
                        overlap = len(p_words.intersection(q_words)) / len(p_words)
                        if overlap >= 0.5:
                            score = max(score, 0.70 * overlap + 0.15)

            # 2. Match on Skill Name
            name_words = set(re.findall(r"\w+", skill.name.lower()))
            if name_words:
                overlap = len(name_words.intersection(q_words)) / len(name_words)
                if overlap >= 0.5:
                    score = max(score, 0.75 * overlap)

            if score > best_score and score >= self.confidence_threshold:
                best_score = score
                best_skill = skill

        if best_skill and best_score >= self.confidence_threshold:
            return best_skill, round(best_score, 2)

        return None
