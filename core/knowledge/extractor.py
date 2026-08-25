"""Knowledge Extractor parsing concepts, categories, and relationships from learning statements."""

import logging
import re
from typing import Any, Dict, List, Optional
from .models import KnowledgeCategory, LearningExtractionResult

logger = logging.getLogger("raj.knowledge.extractor")


class KnowledgeExtractor:
    """Parses natural language notes and learning inputs into structured concepts and relationships."""

    CATEGORY_KEYWORDS = {
        KnowledgeCategory.AI_ML: [
            "ai", "ml", "machine learning", "deep learning", "neural network", "transformer",
            "transformers", "attention", "pytorch", "tensorflow", "llm", "embedding", "backpropagation"
        ],
        KnowledgeCategory.SYSTEM_DESIGN: [
            "system design", "architecture", "distributed", "concurrency", "asyncio", "cache",
            "redis", "load balancer", "microservices", "sqlite", "wal", "database"
        ],
        KnowledgeCategory.SOFTWARE_ENGINEERING: [
            "python", "fastapi", "testing", "pytest", "refactoring", "git", "clean code",
            "design pattern", "decorator", "oop"
        ],
        KnowledgeCategory.DATA_ANALYSIS: [
            "numpy", "pandas", "data analysis", "data manipulation", "dataframe", "matplotlib", "statistics"
        ],
        KnowledgeCategory.ALGORITHMS: [
            "algorithms", "data structures", "binary search", "graph", "tree", "dynamic programming", "sorting"
        ],
        KnowledgeCategory.FOUNDER_STARTUP: [
            "startup", "founder", "mvp", "product", "market", "runway", "monetization", "innosphere"
        ],
    }

    def extract(self, text: str) -> LearningExtractionResult:
        """Extract structured topic, category, concepts, and skills from text."""
        t_clean = text.strip()
        t_lower = t_clean.lower()

        # 1. Infer Category
        matched_cat = KnowledgeCategory.GENERAL
        max_overlap = 0

        for cat, keywords in self.CATEGORY_KEYWORDS.items():
            overlap = sum(1 for kw in keywords if kw in t_lower)
            if overlap > max_overlap:
                max_overlap = overlap
                matched_cat = cat

        # 2. Extract Key Concepts (e.g. NumPy, Pandas, Transformers, FastAPI)
        concepts = []
        words = re.findall(r"\b[A-Za-z0-9_+-]+\b", t_clean)

        # Standard known entities
        known_entities = {
            "numpy": "NumPy",
            "pandas": "Pandas",
            "transformers": "Transformers",
            "transformer": "Transformers",
            "attention": "Attention Mechanism",
            "pytorch": "PyTorch",
            "fastapi": "FastAPI",
            "sqlite": "SQLite",
            "asyncio": "AsyncIO",
            "decorators": "Python Decorators",
            "indexing": "SQL Indexing",
            "innosphere": "InnoSphere",
        }

        for w in words:
            if w.lower() in known_entities and known_entities[w.lower()] not in concepts:
                concepts.append(known_entities[w.lower()])

        if not concepts:
            # Fallback: capitalize meaningful nouns
            concepts = [w.capitalize() for w in words if len(w) > 4 and w.lower() not in {"remember", "completed", "learned", "studied"}][:3]

        # 3. Infer Mastered Skills
        skills = []
        if "numpy" in t_lower or "pandas" in t_lower:
            skills.append("Data Analysis & DataFrame Manipulation")
        if "transformer" in t_lower or "attention" in t_lower:
            skills.append("Transformer Model Architecture")
        if "fastapi" in t_lower:
            skills.append("Async API Engineering")
        if "sqlite" in t_lower:
            skills.append("Embedded Database Architecture")

        # 4. Infer Related Topics
        related = []
        if matched_cat == KnowledgeCategory.AI_ML:
            related.extend(["Deep Learning", "LLM", "Neural Networks"])
        elif matched_cat == KnowledgeCategory.DATA_ANALYSIS:
            related.extend(["Python", "Machine Learning", "Statistics"])
        elif matched_cat == KnowledgeCategory.SYSTEM_DESIGN:
            related.extend(["Scalability", "Database Optimization"])

        topic_title = concepts[0] if concepts else "Technical Concept"
        if len(concepts) > 1:
            topic_title = f"{concepts[0]} & {concepts[1]}"

        return LearningExtractionResult(
            topic=topic_title,
            category=matched_cat,
            summary=t_clean,
            concepts=concepts,
            skills_mastered=skills,
            related_to=related[:3],
            confidence=0.95,
        )
