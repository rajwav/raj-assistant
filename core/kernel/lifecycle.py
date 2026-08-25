"""System Kernel & Lifecycle Manager for RAJ OS."""

import asyncio
import logging
import signal
import time
from typing import Any, Callable, Coroutine, Dict, List, Optional
from ..config import AppConfig, load_settings
from ..environment import EnvironmentProfile, EnvironmentScanner
from .event_bus import EventBus
from .health import HealthMonitor, HealthState, HealthStatus

logger = logging.getLogger("raj.kernel")


class SystemKernel:
    """The central runtime kernel coordinating lifecycle, workers, and events."""

    def __init__(self, config: Optional[AppConfig] = None):
        self.config = config or load_settings()
        self.event_bus = EventBus()
        self.health_monitor = HealthMonitor()
        self.environment: Optional[EnvironmentProfile] = None
        self.is_running = False
        self._background_tasks: List[asyncio.Task] = []
        self._shutdown_event = asyncio.Event()

    async def boot(self) -> None:
        """Boot the RAJ OS kernel and initialize core subsystems."""
        if self.is_running:
            logger.warning("Kernel is already running.")
            return

        logger.info("Booting RAJ OS System Kernel...")
        await self.event_bus.publish("kernel.booting", "kernel", {"version": self.config.system.version})

        # 1. Probe Environment
        scanner = EnvironmentScanner(ollama_endpoint=self.config.router.default_local_provider)
        self.environment = await scanner.scan()
        logger.info(f"Environment detected: {self.environment.summary()}")

        # 2. Register Built-in Health Probes
        self.health_monitor.register_probe("kernel", self._kernel_health_probe)

        # 3. Start Heartbeat Loop
        heartbeat_task = asyncio.create_task(self._heartbeat_loop(), name="raj_heartbeat")
        self._background_tasks.append(heartbeat_task)

        self.is_running = True
        self._setup_signals()

        await self.event_bus.publish(
            "kernel.ready",
            "kernel",
            {
                "data_dir": str(self.config.system.resolved_data_dir),
                "environment": self.environment.model_dump(),
            },
        )
        logger.info("RAJ OS Kernel booted successfully.")

    async def _kernel_health_probe(self):
        from .health import ComponentHealth
        return ComponentHealth(
            name="kernel",
            status=HealthState.HEALTHY,
            message="Kernel event bus and lifecycle operational",
            details={
                "active_workers": len(self._background_tasks),
                "event_history_count": len(self.event_bus._history),
            },
        )

    def spawn_worker(self, coro: Coroutine[Any, Any, None], name: str = "worker") -> asyncio.Task:
        """Spawn a tracked background worker."""
        task = asyncio.create_task(coro, name=f"raj_{name}")
        self._background_tasks.append(task)
        task.add_done_callback(lambda t: self._cleanup_task(t))
        return task

    def _cleanup_task(self, task: asyncio.Task) -> None:
        if task in self._background_tasks:
            self._background_tasks.remove(task)
        if not task.cancelled() and task.exception():
            logger.error(f"Background worker '{task.get_name()}' failed: {task.exception()}")

    async def schedule_periodic(
        self, interval_seconds: float, func: Callable[[], Coroutine[Any, Any, None]], name: str = "periodic"
    ) -> asyncio.Task:
        """Schedule a periodic async task."""
        async def _loop():
            while not self._shutdown_event.is_set():
                try:
                    await func()
                except asyncio.CancelledError:
                    break
                except Exception as e:
                    logger.error(f"Periodic task '{name}' encountered error: {e}", exc_info=True)
                try:
                    await asyncio.sleep(interval_seconds)
                except asyncio.CancelledError:
                    break

        return self.spawn_worker(_loop(), name=name)

    async def _heartbeat_loop(self) -> None:
        interval = self.config.kernel.heartbeat_interval_seconds
        while not self._shutdown_event.is_set():
            try:
                status = await self.health_monitor.check_health()
                await self.event_bus.publish(
                    "kernel.heartbeat",
                    "kernel",
                    {"health": status.model_dump()},
                )
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Heartbeat loop error: {e}")

            try:
                await asyncio.sleep(interval)
            except asyncio.CancelledError:
                break

    def _setup_signals(self) -> None:
        """Attach POSIX signal handlers when on main thread."""
        try:
            loop = asyncio.get_running_loop()
            for sig in (signal.SIGINT, signal.SIGTERM):
                loop.add_signal_handler(sig, lambda s=sig: asyncio.create_task(self.shutdown()))
        except (NotImplementedError, RuntimeError):
            # Non-main thread or Windows/unsupported environment
            pass

    async def shutdown(self) -> None:
        """Gracefully shut down all background tasks and kernel components."""
        if not self.is_running:
            return

        logger.info("Initiating graceful shutdown of RAJ OS Kernel...")
        self._shutdown_event.set()
        await self.event_bus.publish("kernel.shutting_down", "kernel", {})

        # Cancel all background tasks
        for task in list(self._background_tasks):
            if not task.done():
                task.cancel()

        if self._background_tasks:
            timeout = self.config.kernel.graceful_shutdown_timeout_seconds
            await asyncio.wait(self._background_tasks, timeout=timeout)

        self.is_running = False
        await self.event_bus.publish("kernel.stopped", "kernel", {})
        logger.info("RAJ OS Kernel shutdown complete.")
