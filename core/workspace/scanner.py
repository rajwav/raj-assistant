"""Workspace Scanner inspecting active directories, files, frameworks, dependencies, and entrypoints."""

import os
from pathlib import Path
from typing import List, Optional, Set
from .models import WorkspaceProfile

IGNORE_DIRS = {
    ".git",
    ".venv",
    "venv",
    "env",
    "__pycache__",
    "node_modules",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".gemini",
    "dist",
    "build",
    ".eggs",
    ".tox",
    ".coverage",
}


class WorkspaceScanner:
    """Scans and profiles a software workspace."""

    def __init__(self, root_dir: Optional[Path | str] = None):
        self.root_dir = Path(root_dir) if root_dir else Path.cwd()

    def scan(self, max_depth: int = 5) -> WorkspaceProfile:
        """Inspect the directory tree and extract comprehensive WorkspaceProfile."""
        root = self.root_dir.resolve()
        project_name = root.name

        languages: Set[str] = set()
        frameworks: Set[str] = set()
        databases: Set[str] = set()
        package_managers: Set[str] = set()
        config_files: List[str] = []
        entry_points: List[str] = []
        key_directories: List[str] = []

        total_files = 0
        total_directories = 0

        # Known entry point names
        known_entry_names = {
            "main.py",
            "app.py",
            "index.py",
            "server.py",
            "cli.py",
            "main.ts",
            "index.ts",
            "server.ts",
            "main.js",
            "index.js",
            "server.js",
        }

        # 1. Walk directory tree
        for current_root, dirs, files in os.walk(root):
            rel_root = os.path.relpath(current_root, root)
            
            # Prune ignored directories in-place
            dirs[:] = [d for d in dirs if d not in IGNORE_DIRS and not d.startswith(".")]

            if rel_root == ".":
                key_directories.extend([d for d in dirs if not d.startswith(".")])
            else:
                total_directories += 1

            # Depth limit check
            depth = len(Path(rel_root).parts)
            if rel_root != "." and depth > max_depth:
                continue

            for filename in files:
                if filename.startswith("."):
                    continue

                total_files += 1
                rel_file_path = os.path.normpath(os.path.join(rel_root, filename)) if rel_root != "." else filename
                ext = Path(filename).suffix.lower()

                # Language detection
                if ext == ".py":
                    languages.add("Python")
                elif ext in (".js", ".jsx", ".mjs"):
                    languages.add("JavaScript")
                elif ext in (".ts", ".tsx"):
                    languages.add("TypeScript")
                elif ext == ".rs":
                    languages.add("Rust")
                elif ext == ".go":
                    languages.add("Go")
                elif ext in (".java", ".kt"):
                    languages.add("Java")
                elif ext in (".sql", ".sqlite", ".sqlite3", ".db"):
                    databases.add("SQLite")

                # Package manager / config files
                if filename in (
                    "pyproject.toml",
                    "requirements.txt",
                    "Pipfile",
                    "setup.py",
                    "package.json",
                    "Cargo.toml",
                    "pom.xml",
                    "build.gradle",
                    "go.mod",
                    "docker-compose.yml",
                    "Dockerfile",
                ):
                    config_files.append(rel_file_path)

                # Entry point detection
                if filename in known_entry_names:
                    entry_points.append(rel_file_path)
                elif "cli" in rel_file_path and filename.endswith(".py"):
                    if rel_file_path not in entry_points:
                        entry_points.append(rel_file_path)

        # 2. Inspect configuration files for dependencies & frameworks
        self._inspect_python_configs(root, frameworks, databases, package_managers)
        self._inspect_node_configs(root, frameworks, databases, package_managers)
        self._inspect_rust_configs(root, frameworks, package_managers)

        # 3. Determine Primary Language
        primary_lang = "Unknown"
        if "Python" in languages:
            primary_lang = "Python"
        elif "TypeScript" in languages:
            primary_lang = "TypeScript"
        elif "JavaScript" in languages:
            primary_lang = "JavaScript"
        elif "Rust" in languages:
            primary_lang = "Rust"
        elif "Go" in languages:
            primary_lang = "Go"
        elif languages:
            primary_lang = next(iter(languages))

        # Default fallback for AsyncIO if Python with asyncio usage
        if "Python" in languages and not frameworks:
            frameworks.add("AsyncIO")

        return WorkspaceProfile(
            name=project_name,
            root_path=str(root),
            primary_language=primary_lang,
            languages=sorted(list(languages)),
            frameworks=sorted(list(frameworks)),
            databases=sorted(list(databases)),
            package_managers=sorted(list(package_managers)),
            total_files=total_files,
            total_directories=total_directories,
            entry_points=sorted(entry_points),
            config_files=sorted(config_files),
            key_directories=sorted(key_directories),
        )

    def _inspect_python_configs(
        self,
        root: Path,
        frameworks: Set[str],
        databases: Set[str],
        package_managers: Set[str],
    ) -> None:
        """Parse pyproject.toml / requirements.txt for libraries."""
        # pyproject.toml
        pyproj_path = root / "pyproject.toml"
        if pyproj_path.exists():
            package_managers.add("pip / pyproject.toml")
            try:
                content = pyproj_path.read_text(encoding="utf-8").lower()
                if "fastapi" in content:
                    frameworks.add("FastAPI")
                if "django" in content:
                    frameworks.add("Django")
                if "flask" in content:
                    frameworks.add("Flask")
                if "streamlit" in content:
                    frameworks.add("Streamlit")
                if "asyncio" in content or "anyio" in content or "aiosqlite" in content:
                    frameworks.add("AsyncIO")
                if "sqlite" in content or "aiosqlite" in content:
                    databases.add("SQLite")
                if "psycopg" in content or "asyncpg" in content or "postgres" in content:
                    databases.add("PostgreSQL")
                if "redis" in content:
                    databases.add("Redis")
            except Exception:
                pass

        # requirements.txt
        req_path = root / "requirements.txt"
        if req_path.exists():
            package_managers.add("pip / requirements.txt")
            try:
                content = req_path.read_text(encoding="utf-8").lower()
                if "fastapi" in content:
                    frameworks.add("FastAPI")
                if "django" in content:
                    frameworks.add("Django")
                if "flask" in content:
                    frameworks.add("Flask")
                if "streamlit" in content:
                    frameworks.add("Streamlit")
                if "aiosqlite" in content or "sqlite3" in content:
                    databases.add("SQLite")
                if "psycopg" in content or "asyncpg" in content:
                    databases.add("PostgreSQL")
            except Exception:
                pass

    def _inspect_node_configs(
        self,
        root: Path,
        frameworks: Set[str],
        databases: Set[str],
        package_managers: Set[str],
    ) -> None:
        """Parse package.json for JS/TS frameworks."""
        pkg_path = root / "package.json"
        if pkg_path.exists():
            package_managers.add("npm")
            try:
                content = pkg_path.read_text(encoding="utf-8").lower()
                if "next" in content:
                    frameworks.add("Next.js")
                if "react" in content:
                    frameworks.add("React")
                if "vue" in content:
                    frameworks.add("Vue")
                if "express" in content:
                    frameworks.add("Express")
                if "prisma" in content or "pg" in content or "postgres" in content:
                    databases.add("PostgreSQL")
                if "mongodb" in content or "mongoose" in content:
                    databases.add("MongoDB")
            except Exception:
                pass

    def _inspect_rust_configs(
        self, root: Path, frameworks: Set[str], package_managers: Set[str]
    ) -> None:
        """Parse Cargo.toml for Rust crates."""
        cargo_path = root / "Cargo.toml"
        if cargo_path.exists():
            package_managers.add("cargo")
            try:
                content = cargo_path.read_text(encoding="utf-8").lower()
                if "tokio" in content:
                    frameworks.add("Tokio")
                if "actix" in content:
                    frameworks.add("Actix-Web")
                if "axum" in content:
                    frameworks.add("Axum")
            except Exception:
                pass
