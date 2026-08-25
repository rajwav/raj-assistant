"""Task Intent & Privacy/PII Classifier for RAJ OS Cognitive Router."""

import re
from typing import List, Set
from .types import RouteDecision, TaskDomain

# 1. Programming Frameworks & Libraries
FRAMEWORKS: Set[str] = {
    "fastapi", "flask", "django", "express", "react", "nextjs", "next.js",
    "vue", "svelte", "angular", "pytorch", "tensorflow", "keras", "tailwind",
    "tailwindcss", "pydantic", "sqlalchemy", "prisma", "langchain", "langgraph",
    "node", "nodejs", "spring", "springboot", "gin", "actix", "axum",
}

# 2. Development Verbs & Technical Keywords
DEV_VERBS: Set[str] = {
    "build", "implement", "debug", "refactor", "fix", "scaffold",
    "optimize", "write", "develop", "test", "compile", "generate", "deploy",
}

TECH_KEYWORDS: Set[str] = {
    "api", "router", "endpoint", "database", "frontend", "backend",
    "microservice", "schema", "component", "function", "class", "module",
    "script", "docker", "dockerfile", "git", "github", "query", "sql", "sqlite",
    "postgres", "graphql", "rest", "webhook", "json", "yaml", "html", "css",
    "python", "javascript", "typescript", "rust", "golang", "go", "java", "c++",
    "algorithm", "unit test", "pytest", "dashboard",
}

# 3. System Automation & OS Control Keywords
AUTOMATION_VERBS: Set[str] = {
    "open", "launch", "run command", "execute command", "close", "restart",
    "automate", "schedule", "click", "browse", "switch to",
}

AUTOMATION_TARGETS: List[str] = [
    "vs code", "vscode", "terminal", "browser", "chrome", "safari",
    "finder", "app", "application", "window", "tab", "process",
]

# 4. Research & Analysis Keywords
RESEARCH_VERBS: Set[str] = {
    "analyze", "research", "compare", "investigate", "evaluate", "synthesize", "explain", "summarize",
}

RESEARCH_NOUNS: List[str] = [
    "paper", "research paper", "study", "market", "trend", "trends", "literature",
    "benchmark", "survey", "report", "article", "findings",
]

# 5. Personal Memory & Preference Keywords (Phrases)
PERSONAL_PREFERENCE_PHRASES: List[str] = [
    "remember my", "remember that i", "my preference", "my preferences",
    "my working style", "my private", "my secret", "keep this private",
    "do not share", "my health", "my ssn", "my salary", "my credentials",
]

# 6. Strict PII Patterns (Regex)
PII_PATTERNS = [
    re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),  # SSN
    re.compile(r"\b(password|api_key|secret|token|credential)\s*([:=]|is)\s*\S+", re.IGNORECASE),
    re.compile(r"\b(sk-[a-zA-Z0-9_\-]{15,})\b"),
    re.compile(r"\b(ghp_[a-zA-Z0-9]{20,})\b"),
]


class TaskClassifier:
    """Classifies user queries into domains with explainable confidence scoring."""

    def classify(self, query: str, local_only: bool = False) -> RouteDecision:
        query_clean = query.strip()
        query_lower = query_clean.lower()
        words = set(re.findall(r"[a-z0-9\.\_\-]+", query_lower))

        # ----------------------------------------------------
        # 1. Private / Personal Memory Tier
        # ----------------------------------------------------
        has_pii = any(pattern.search(query_clean) for pattern in PII_PATTERNS)
        matched_personal = [p for p in PERSONAL_PREFERENCE_PHRASES if p in query_lower]

        if local_only or has_pii or (matched_personal and not (words & FRAMEWORKS)):
            matched = []
            if local_only:
                matched.append("local-only flag")
            if has_pii:
                matched.append("PII credential pattern")
            if matched_personal:
                matched.extend(matched_personal)

            confidence = 0.98 if has_pii else 0.92
            return RouteDecision(
                provider="ollama",
                model="qwen2.5:7b",
                domain=TaskDomain.PRIVATE_DATA,
                is_private=True,
                confidence=confidence,
                reason=f"Personal / privacy intent detected ({', '.join(matched[:3])}). Routed to local Ollama.",
            )

        # ----------------------------------------------------
        # 2. System Automation Tier (OS, Apps, Commands)
        # ----------------------------------------------------
        matched_auto_verbs = {v for v in AUTOMATION_VERBS if v in query_lower}
        matched_auto_targets = [t for t in AUTOMATION_TARGETS if t in query_lower]

        if matched_auto_verbs and matched_auto_targets and not (words & FRAMEWORKS):
            confidence = min(0.95, 0.85 + 0.03 * (len(matched_auto_verbs) + len(matched_auto_targets)))
            verbs_str = ", ".join(matched_auto_verbs)
            targets_str = ", ".join(matched_auto_targets)
            return RouteDecision(
                provider="cloud",
                model="claude-3-7-sonnet-latest",
                domain=TaskDomain.SYSTEM_AUTOMATION,
                is_private=False,
                confidence=round(confidence, 2),
                reason=f"System automation request (action: '{verbs_str}', target: '{targets_str}'). Routed to high-precision tool model.",
            )

        # ----------------------------------------------------
        # 3. Coding & Software Engineering Tier
        # ----------------------------------------------------
        matched_frameworks = words & FRAMEWORKS
        matched_dev_verbs = words & DEV_VERBS
        matched_tech_keywords = words & TECH_KEYWORDS

        is_coding = (
            bool(matched_frameworks)
            or (bool(matched_dev_verbs) and bool(matched_tech_keywords))
            or len(matched_tech_keywords) >= 2
            or ("code" in words and bool(matched_dev_verbs))
        )

        if is_coding:
            signals = list(matched_frameworks | matched_dev_verbs | matched_tech_keywords)
            if "code" in words:
                signals.append("code")
            score = 0.86 + min(0.12, 0.03 * len(signals))
            return RouteDecision(
                provider="cloud",
                model="claude-3-7-sonnet-latest",
                domain=TaskDomain.CODING,
                is_private=False,
                confidence=round(score, 2),
                reason=f"Software engineering request (signals: {', '.join(signals[:4])}). Routed to flagship coding model.",
            )

        # ----------------------------------------------------
        # 4. Research & Deep Analysis Tier
        # ----------------------------------------------------
        matched_research_verbs = words & RESEARCH_VERBS
        matched_research_nouns = [n for n in RESEARCH_NOUNS if n in query_lower]

        if matched_research_verbs and (matched_research_nouns or "paper" in query_lower):
            signals = list(matched_research_verbs) + matched_research_nouns
            score = 0.85 + min(0.10, 0.03 * len(signals))
            return RouteDecision(
                provider="cloud",
                model="gemini-3.6-flash",
                domain=TaskDomain.RESEARCH,
                is_private=False,
                confidence=round(score, 2),
                reason=f"Research & analysis query (signals: {', '.join(signals[:3])}). Routed to multimodal research model.",
            )

        # ----------------------------------------------------
        # 5. General Conversational Fast Path (Default)
        # ----------------------------------------------------
        return RouteDecision(
            provider="cloud",
            model="gemini-3.6-flash",
            domain=TaskDomain.GENERAL_CHAT,
            is_private=False,
            confidence=0.75,
            reason="Conversational dialogue / general inquiry. Routed to low-latency fast path.",
        )
