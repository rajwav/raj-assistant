"""Data models for Single-Orchestrator Subagents and Task Delegation."""

from datetime import datetime, timezone
from enum import Enum
import time
import uuid
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from ..security.permissions import PermissionRing


class AgentStatus(str, Enum):
    AVAILABLE = "available"
    BUSY = "busy"
    ERROR = "error"
    TERMINATED = "terminated"


class AgentType(str, Enum):
    RESEARCHER = "researcher"
    LEARNING_COACH = "learning_coach"
    AUDITOR = "auditor"
    DOCUMENT_ANALYST = "document_analyst"
    BROWSER = "browser"
    FACT_CHECKER = "fact_checker"


class AgentProfile(BaseModel):
    """Metadata describing a specialized subagent worker."""

    id: str = Field(default_factory=lambda: f"agent_{uuid.uuid4().hex[:6]}")
    name: str
    agent_type: AgentType
    purpose: str
    allowed_capabilities: List[str] = Field(default_factory=list)
    permission_ring: PermissionRing = PermissionRing.RING_1
    status: AgentStatus = AgentStatus.AVAILABLE
    created_at: float = Field(default_factory=time.time)


class AgentTaskExecution(BaseModel):
    """Audit log record for an ephemeral agent execution."""

    id: str = Field(default_factory=lambda: f"exec_{uuid.uuid4().hex[:8]}")
    agent_name: str
    task: str
    permission_ring: str = "RING_1"
    status: str = "completed"
    result: str = ""
    latency_ms: int = 0
    created_at: float = Field(default_factory=time.time)


class ResearchResult(BaseModel):
    """Structured synthesis returned by ResearchAgent."""

    topic: str
    sources: List[str] = Field(default_factory=list)
    key_insights: List[str] = Field(default_factory=list)
    summary: str


class LearningPathResult(BaseModel):
    """Personalized learning trajectory returned by LearningCoachAgent."""

    goal: str
    current_level: str
    recommended_path: List[Dict[str, str]] = Field(default_factory=list)
    estimated_weeks: int = 4
    key_milestones: List[str] = Field(default_factory=list)


class AuditReport(BaseModel):
    """Comprehensive system integrity report returned by SystemAuditorAgent."""

    overall_score: float = 0.95 # 0.0 to 1.0 (e.g. 95%)
    database_status: str = "Healthy"
    memory_count: int = 0
    provider_status: Dict[str, bool] = Field(default_factory=dict)
    security_status: str = "Permission Rings Active & Validated"
    workspace_status: str = "Clean"
    issues: List[str] = Field(default_factory=list)


class DocumentAnalysisResult(BaseModel):
    """Structured literature synthesis and document Q&A returned by DocumentAnalystAgent."""

    query: str
    documents_consulted: List[str] = Field(default_factory=list)
    key_findings: List[str] = Field(default_factory=list)
    synthesis: str = ""
    direct_answer: str = ""
    relevance_score: float = 0.90


class BrowserTaskResult(BaseModel):
    """Structured browsing output returned by BrowserAgent."""

    url: str
    title: str = ""
    domain: str = ""
    markdown_text: str = ""
    summary: str = ""
    outbound_links: List[str] = Field(default_factory=list)
    screenshot_path: Optional[str] = None
    ingested_to_brain: bool = False
    trust_level: str = "UNVERIFIED"


class FactCheckVerdict(str, Enum):
    VERIFIED = "VERIFIED"
    CONTRADICTED = "CONTRADICTED"
    UNVERIFIED = "UNVERIFIED"


class FactCheckReport(BaseModel):
    """Factual verification report returned by FactCheckerAgent."""

    claim: str
    verdict: FactCheckVerdict = FactCheckVerdict.VERIFIED
    confidence: float = 0.90
    supporting_evidence: List[str] = Field(default_factory=list)
    contradicting_evidence: List[str] = Field(default_factory=list)
    source_urls: List[str] = Field(default_factory=list)
    reasoning: str = ""


