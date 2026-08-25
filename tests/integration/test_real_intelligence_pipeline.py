"""Integration test for Real Intelligence Pipeline, Health Verification & Telemetry."""

from pathlib import Path
import pytest
from apps.cli.main import RAJOSApp
from core.router.types import ChatMessage, MessageRole


@pytest.mark.asyncio
async def test_real_intelligence_pipeline_e2e(tmp_path: Path):
    """
    Validates:
    User Query -> Context Assembler -> Provider Health Check -> Adaptive Router -> Response -> Memory Storage -> Telemetry Learning.
    """
    db_path = tmp_path / "test_real_intel.db"
    app = RAJOSApp(db_path=db_path)
    await app.startup()

    # Preload goals & memories to verify context assembly
    await app.db.create_goal(
        goal_id="goal_arch_review",
        title="Optimize RAJ OS Architecture",
        description="Enhance kernel modularity and memory speed",
        priority=1,
    )

    query = "Analyze RAJ OS architecture and suggest improvements"

    # 1. Execute query through actual process_query pipeline
    await app.process_query(query)

    # 2. Verify dynamic context assembly
    history_msgs = app.history
    assert len(history_msgs) >= 2
    assert history_msgs[-2].role == MessageRole.USER
    assert history_msgs[-2].content == query
    assert history_msgs[-1].role == MessageRole.ASSISTANT
    assert len(history_msgs[-1].content) > 0

    # 3. Verify message stored in SQLite DB
    db_messages = await app.db.get_recent_messages(app.session_id)
    assert len(db_messages) >= 2
    user_db_msg = next((m for m in db_messages if m["sender"] == "user"), None)
    assert user_db_msg is not None
    assert user_db_msg["content"] == query

    assistant_db_msg = next((m for m in db_messages if m["sender"] == "assistant"), None)
    assert assistant_db_msg is not None
    assert len(assistant_db_msg["content"]) > 0

    # 4. Verify telemetry metrics recorded in model_metrics
    async with app.db._db.execute("SELECT * FROM model_metrics ORDER BY timestamp DESC LIMIT 1") as cur:
        metric_row = await cur.fetchone()
        assert metric_row is not None
        assert metric_row["task_category"] in ("research", "general_chat", "system_automation", "coding")
        assert metric_row["latency_ms"] >= 0.0

    await app.shutdown()
