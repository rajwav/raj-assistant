"""Unit tests for the RAJ OS Kernel and Event Bus."""

import asyncio
import pytest
from core.config import AppConfig, KernelSettings, SystemSettings
from core.kernel.event_bus import Event, EventBus
from core.kernel.health import HealthState
from core.kernel.lifecycle import SystemKernel


@pytest.mark.asyncio
async def test_event_bus_pub_sub():
    bus = EventBus()
    received_events = []

    async def sample_handler(event: Event):
        received_events.append(event)

    bus.subscribe("agent.*", sample_handler)

    # Publish matching event
    await bus.publish("agent.proposal", "coder_agent", {"intent": "write_file"})
    # Publish non-matching event
    await bus.publish("memory.decay", "pruner", {"pruned": 5})

    assert len(received_events) == 1
    assert received_events[0].topic == "agent.proposal"
    assert received_events[0].source == "coder_agent"
    assert received_events[0].payload["intent"] == "write_file"


@pytest.mark.asyncio
async def test_kernel_lifecycle_and_health(temp_data_dir):
    config = AppConfig(
        system=SystemSettings(data_dir=str(temp_data_dir)),
        kernel=KernelSettings(heartbeat_interval_seconds=1, graceful_shutdown_timeout_seconds=2),
    )
    kernel = SystemKernel(config=config)

    events_captured = []
    kernel.event_bus.subscribe("kernel.*", lambda e: events_captured.append(e.topic))

    await kernel.boot()
    assert kernel.is_running is True
    assert kernel.environment is not None

    # Verify health check probe
    health = await kernel.health_monitor.check_health()
    assert health.overall_status in (HealthState.HEALTHY, HealthState.DEGRADED)
    assert "kernel" in health.components

    # Verify background task execution
    worker_ran = False

    async def sample_worker():
        nonlocal worker_ran
        worker_ran = True

    kernel.spawn_worker(sample_worker(), name="test_worker")
    await asyncio.sleep(0.1)
    assert worker_ran is True

    await kernel.shutdown()
    assert kernel.is_running is False
    assert "kernel.booting" in events_captured
    assert "kernel.ready" in events_captured
    assert "kernel.stopped" in events_captured
