"""Health Monitoring & Watchdog Subsystem for RAJ OS Kernel."""

from enum import Enum
import logging
import os
import time
from typing import Any, Callable, Coroutine, Dict, List, Optional
from pydantic import BaseModel, Field

logger = logging.getLogger("raj.kernel.health")


class HealthState(str, Enum):
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"


class ComponentHealth(BaseModel):
    name: str
    status: HealthState
    message: str = "OK"
    latency_ms: float = 0.0
    details: Dict[str, Any] = Field(default_factory=dict)
    checked_at: float = Field(default_factory=time.time)


class HealthStatus(BaseModel):
    overall_status: HealthState
    uptime_seconds: float
    components: Dict[str, ComponentHealth] = Field(default_factory=dict)
    system_metrics: Dict[str, Any] = Field(default_factory=dict)
    timestamp: float = Field(default_factory=time.time)


HealthProbe = Callable[[], Coroutine[Any, Any, ComponentHealth]]


class HealthMonitor:
    """Monitors system components and reports real-time health status."""

    def __init__(self, start_time: Optional[float] = None):
        self.start_time = start_time or time.time()
        self._probes: Dict[str, HealthProbe] = {}

    def register_probe(self, name: str, probe: HealthProbe) -> None:
        """Register an async health probe."""
        self._probes[name] = probe

    async def check_health(self) -> HealthStatus:
        """Execute all registered probes and aggregate system health."""
        components: Dict[str, ComponentHealth] = {}
        overall = HealthState.HEALTHY

        for name, probe in self._probes.items():
            start = time.perf_counter()
            try:
                comp_health = await probe()
                comp_health.latency_ms = round((time.perf_counter() - start) * 1000, 2)
                components[name] = comp_health
                if comp_health.status == HealthState.UNHEALTHY:
                    overall = HealthState.UNHEALTHY
                elif comp_health.status == HealthState.DEGRADED and overall != HealthState.UNHEALTHY:
                    overall = HealthState.DEGRADED
            except Exception as e:
                latency = round((time.perf_counter() - start) * 1000, 2)
                components[name] = ComponentHealth(
                    name=name,
                    status=HealthState.UNHEALTHY,
                    message=f"Probe failed: {str(e)}",
                    latency_ms=latency,
                )
                overall = HealthState.UNHEALTHY

        uptime = round(time.time() - self.start_time, 2)
        system_metrics = {
            "pid": os.getpid(),
            "load_avg": os.getloadavg() if hasattr(os, "getloadavg") else [],
        }

        return HealthStatus(
            overall_status=overall,
            uptime_seconds=uptime,
            components=components,
            system_metrics=system_metrics,
        )
