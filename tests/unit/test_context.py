"""Unit tests for the Context Engineering Foundation (Persona, Token Budget, Assembler)."""

from pathlib import Path
import pytest

from core.context.assembler import ContextAssembler
from core.context.persona import PersonaManager, UserProfile
from core.context.token_budget import TokenBudgetManager
from core.context.types import ContextSection, TokenBudget
from core.memory.database import DatabaseManager
from core.router.types import ChatMessage, MessageRole


def test_persona_loading():
    mgr = PersonaManager()
    persona = mgr.load()

    assert persona.name == "Raj"
    assert persona.role == "AI Systems Architect & Founder"
    assert persona.working_style.bias_for_action is True
    assert persona.preferences.primary_language == "Python"
    assert persona.preferences.backend_framework == "FastAPI"

    snippet = mgr.to_system_prompt_snippet()
    assert "### USER PERSONA & PROFILE" in snippet
    assert "Raj" in snippet
    assert "FastAPI" in snippet


def test_token_budget_manager():
    budget_mgr = TokenBudgetManager(TokenBudget(max_total_tokens=100, system_prompt_budget=50, history_budget=30))

    # Test token estimate
    sample_text = "This is a short text sample for testing token budgeting in RAJ OS."
    tokens = budget_mgr.estimate_tokens(sample_text)
    assert tokens > 0

    # Test history trimming
    history = [
        ChatMessage(role=MessageRole.USER, content="First old message " * 10),
        ChatMessage(role=MessageRole.ASSISTANT, content="Second old message " * 10),
        ChatMessage(role=MessageRole.USER, content="Recent message"),
        ChatMessage(role=MessageRole.ASSISTANT, content="Recent response"),
    ]
    trimmed = budget_mgr.trim_history(history, max_tokens=30)
    assert len(trimmed) <= len(history)
    assert trimmed[-1].content == "Recent response"

    # Test section assembly within budget
    sections = [
        ContextSection(title="P1", content="Critical Instruction", priority=1),
        ContextSection(title="P2", content="Secondary Goals", priority=2),
        ContextSection(title="P3", content="Very long non-essential detail " * 50, priority=3),
    ]
    prompt, included = budget_mgr.assemble_sections_within_budget(sections, max_system_tokens=50)
    assert "Critical Instruction" in prompt
    assert len(included) >= 1


@pytest.mark.asyncio
async def test_context_assembler_full_assembly(test_db: DatabaseManager):
    # Setup test database with active goals and corrections
    await test_db.create_goal("goal_mvp", "Launch RAJ OS Core Runtime", "Personal AI OS", priority=10)
    await test_db.record_user_correction(
        correction_id="corr_test",
        session_id=None,
        original_behavior="Verbose explanations",
        user_correction="Provide code directly",
        category="communication",
        learned_rule="Deliver code snippets directly without conversational preamble",
    )

    assembler = ContextAssembler(db=test_db)
    query = "Create a database migration script"
    history = [
        ChatMessage(role=MessageRole.USER, content="Hello"),
        ChatMessage(role=MessageRole.ASSISTANT, content="Hi Raj, how can I assist you today?"),
    ]

    context = await assembler.assemble(user_query=query, history=history)

    assert context.system_prompt != ""
    assert "Raj" in context.system_prompt
    assert "Launch RAJ OS Core Runtime" in context.system_prompt
    assert "Deliver code snippets directly" in context.system_prompt
    assert "ACTIVE WORKSPACE CONTEXT" in context.system_prompt

    # Messages array check: System Message -> History -> Current Query
    assert len(context.messages) == 4
    assert context.messages[0].role == MessageRole.SYSTEM
    assert context.messages[1].role == MessageRole.USER
    assert context.messages[2].role == MessageRole.ASSISTANT
    assert context.messages[3].role == MessageRole.USER
    assert context.messages[3].content == query
    assert context.total_tokens_estimated > 0
