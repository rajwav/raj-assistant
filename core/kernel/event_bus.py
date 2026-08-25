"""Asynchronous Event Mesh for RAJ OS Kernel."""

import asyncio
import fnmatch
import inspect
import logging
import time
from typing import Any, Callable, Coroutine, Dict, List, Optional
from pydantic import BaseModel, Field

logger = logging.getLogger("raj.kernel.event_bus")


class Event(BaseModel):
    """Immutable event envelope."""

    topic: str
    source: str
    payload: Dict[str, Any] = Field(default_factory=dict)
    event_id: str = Field(default_factory=lambda: f"evt_{int(time.time()*1000)}")
    timestamp: float = Field(default_factory=time.time)


EventHandler = Callable[[Event], Coroutine[Any, Any, None] | None]


class EventBus:
    """Decoupled in-memory asynchronous pub/sub event mesh."""

    def __init__(self, history_limit: int = 200):
        self._subscribers: Dict[str, List[EventHandler]] = {}
        self._history: List[Event] = []
        self._history_limit = history_limit
        self._lock = asyncio.Lock()

    def subscribe(self, topic_pattern: str, handler: EventHandler) -> None:
        """Subscribe a callable to a topic pattern (supports wildcards, e.g. 'agent.*')."""
        if topic_pattern not in self._subscribers:
            self._subscribers[topic_pattern] = []
        if handler not in self._subscribers[topic_pattern]:
            self._subscribers[topic_pattern].append(handler)
            logger.debug(f"Subscribed handler {handler} to '{topic_pattern}'")

    def unsubscribe(self, topic_pattern: str, handler: EventHandler) -> None:
        """Remove a subscription."""
        if topic_pattern in self._subscribers and handler in self._subscribers[topic_pattern]:
            self._subscribers[topic_pattern].remove(handler)

    async def publish(self, topic: str, source: str, payload: Optional[Dict[str, Any]] = None) -> Event:
        """Publish an event to all matching subscribers."""
        event = Event(topic=topic, source=source, payload=payload or {})
        
        async with self._lock:
            self._history.append(event)
            if len(self._history) > self._history_limit:
                self._history.pop(0)

        # Find all matching handlers
        tasks = []
        for pattern, handlers in list(self._subscribers.items()):
            if fnmatch.fnmatch(topic, pattern):
                for handler in handlers:
                    tasks.append(self._invoke_handler(handler, event))

        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

        return event

    async def _invoke_handler(self, handler: EventHandler, event: Event) -> None:
        try:
            if inspect.iscoroutinefunction(handler):
                await handler(event)
            else:
                handler(event)
        except Exception as e:
            logger.error(f"Error in event handler {handler} for topic '{event.topic}': {e}", exc_info=True)

    def get_recent_events(self, topic_filter: Optional[str] = None, limit: int = 50) -> List[Event]:
        """Retrieve recent events from the in-memory ring buffer."""
        events = self._history
        if topic_filter:
            events = [e for e in events if fnmatch.fnmatch(e.topic, topic_filter)]
        return events[-limit:]
