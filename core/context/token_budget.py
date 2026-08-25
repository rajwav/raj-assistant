"""Token Budget Management and Context Window Optimization."""

import math
from typing import List, Tuple
from ..router.types import ChatMessage, MessageRole
from .types import ContextSection, TokenBudget


class TokenBudgetManager:
    """Estimates and enforces token limits across context segments."""

    def __init__(self, default_budget: TokenBudget = TokenBudget()):
        self.budget = default_budget

    @staticmethod
    def estimate_tokens(text: str) -> int:
        """Estimate token count (approx 3.8 - 4.0 chars per token for typical English code/text)."""
        if not text:
            return 0
        # Fast heuristic: 1 token ~ 4 characters + word boundary count adjustment
        return max(1, math.ceil(len(text) / 3.8))

    def trim_history(self, messages: List[ChatMessage], max_tokens: int) -> List[ChatMessage]:
        """Keep most recent messages while staying within token budget."""
        if not messages:
            return []

        trimmed: List[ChatMessage] = []
        current_tokens = 0

        # Traverse backwards from newest to oldest
        for msg in reversed(messages):
            msg_tokens = self.estimate_tokens(msg.content)
            if current_tokens + msg_tokens > max_tokens:
                break
            trimmed.append(msg)
            current_tokens += msg_tokens

        # Restore original chronological order
        return list(reversed(trimmed))

    def assemble_sections_within_budget(
        self, sections: List[ContextSection], max_system_tokens: int
    ) -> Tuple[str, List[ContextSection]]:
        """Sort sections by priority and assemble into a single prompt string within budget."""
        # Sort by priority ascending (1 = highest priority)
        sorted_sections = sorted(sections, key=lambda s: s.priority)

        included_sections: List[ContextSection] = []
        accumulated_text = []
        current_tokens = 0

        for sec in sorted_sections:
            sec_text = f"{sec.content}\n"
            tokens = self.estimate_tokens(sec_text)
            sec.token_estimate = tokens

            if current_tokens + tokens <= max_system_tokens:
                included_sections.append(sec)
                accumulated_text.append(sec_text)
                current_tokens += tokens

        return "\n".join(accumulated_text).strip(), included_sections
