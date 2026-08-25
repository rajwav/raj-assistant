"""Decoupled in-memory asynchronous Event Bus for Autonomy Layer."""

import asyncio
import fnmatch
import inspect
import logging
from typing import Any, Callable, Coroutine, Dict, List, Optional
from ..memory.database import DatabaseManager
from .events import AutonomyEvent, EventPriority, EventType

logger = logging.getLogger("raj.autonomy.bus")

AutonomyEventHandler = Callable[[AutonomyEvent], Coroutine[Any, Any, None] | None]


class AutonomyEventBus:
    """Pub/Sub Event Bus with SQLite persistence and wildcard pattern routing."""

    def __init__(self, db: Optional[DatabaseManager] = None, history_limit: int = 100):
        self.db = db
        self.history_limit = history_limit
        self._subscribers: Dict[str, List[AutonomyEventHandler]] = {}
        self._history: List[AutonomyEvent] = []
        self._lock = asyncio.Lock()

    def subscribe(self, pattern: str | EventType, handler: AutonomyEventHandler) -> None:
        """Subscribe a callable to an event type or wildcard pattern."""
        key = pattern.value if isinstance(pattern, EventType) else str(pattern)
        if key not in self._subscribers:
            self._subscribers[key] = []
        if handler not in self._subscribers[key]:
            self._subscribers[key].append(handler)
            logger.debug(f"Subscribed handler to autonomy event: '{key}'")

    def unsubscribe(self, pattern: str | EventType, handler: AutonomyEventHandler) -> None:
        """Remove a subscription."""
        key = pattern.value if isinstance(pattern, EventType) else str(pattern)
        if key in self._subscribers and handler in self._subscribers[key]:
            self._subscribers[key].remove(handler)

    async def publish(
        self,
        event_type: EventType | AutonomyEvent,
        payload: Optional[Dict[str, Any]] = None,
        source: str = "system",
        priority: EventPriority = EventPriority.NORMAL,
    ) -> AutonomyEvent:
        """Create and publish an event to all matching subscribers."""
        if isinstance(event_type, AutonomyEvent):
            event = event_type
        else:
            event = AutonomyEvent(
                event_type=event_type,
                payload=payload or {},
                source=source,
                priority=priority,
            )

        async with self._lock:
            self._history.append(event)
            if len(self._history) > self.history_limit:
                self._history.pop(0)

        # 1. Persist to SQLite
        if self.db:
            try:
                await self.db.record_autonomy_event(
                    event_id=event.id,
                    event_type=event.event_type.value,
                    payload=event.payload,
                    source=event.source,
                    priority=event.priority.value,
                )
            except Exception as e:
                logger.warning(f"Failed to persist autonomy event: {e}")

        # 2. Invoke matching handlers concurrently
        tasks = []
        for pattern, handlers in list(self._subscribers.items()):
            if fnmatch.fnmatch(event.event_type.value, pattern):
                for handler in handlers:
                    tasks.append(self._dispatch_handler(handler, event))

        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

        return event

    async def _dispatch_handler(self, handler: AutonomyEventHandler, event: AutonomyEvent) -> None:
        try:
            if inspect.iscoroutinefunction(handler):
                await handler(event)
            else:
                handler(event)
        except Exception as e:
            logger.error(f"Error in autonomy event handler for '{event.event_type}': {e}", exc_info=True)

    def get_recent_events(self, limit: int = 20) -> List[AutonomyEvent]:
        """Return in-memory ring buffer events."""
        return self._history[-limit:]
