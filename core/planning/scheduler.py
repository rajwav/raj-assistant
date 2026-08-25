"""Schedule Generator structuring daily deep work blocks and learning sprints."""

from typing import Any, Dict, List, Optional
from .models import PriorityItem


class DailyScheduleGenerator:
    """Allocates time blocks to executive daily priorities."""

    DEFAULT_BLOCKS = [
        "09:00 - 12:00 ⚡ Deep Work Block 1: Core Goal Milestone Execution",
        "14:00 - 17:00 🛠️ Deep Work Block 2: RAJ OS Architecture & Engineering",
        "18:00 - 19:15 🏋️ Personal Vitality & Workout Session",
        "20:00 - 21:00 🧠 Spaced Knowledge Review & Continuous Learning",
    ]

    def generate_blocks(self, priorities: List[PriorityItem]) -> List[str]:
        """Generate structured deep work time blocks mapped to top priorities."""
        blocks = []
        if len(priorities) >= 1:
            blocks.append(f"09:00 - 12:00 ⚡ Deep Work Block 1: {priorities[0].title}")
            priorities[0].time_block = "09:00 - 12:00"

        if len(priorities) >= 2:
            blocks.append(f"14:00 - 17:00 🛠️ Deep Work Block 2: {priorities[1].title}")
            priorities[1].time_block = "14:00 - 17:00"

        if len(priorities) >= 3:
            blocks.append(f"18:00 - 19:15 🏋️ Vitality & Routine: {priorities[2].title}")
            priorities[2].time_block = "18:00 - 19:15"

        blocks.append("20:00 - 21:00 🧠 Spaced Knowledge Review & Synthesis")
        return blocks
