"""Git Intelligence Subsystem inspecting branches, commits, and modified file changes."""

import logging
from pathlib import Path
import shutil
import subprocess
from typing import List, Optional
from .models import GitStatusInfo

logger = logging.getLogger("raj.workspace.git")


class GitAnalyzer:
    """Safely extracts git metadata, branch information, and uncommitted changes."""

    def __init__(self, root_dir: Optional[Path | str] = None):
        self.root_dir = Path(root_dir) if root_dir else Path.cwd()

    def analyze(self) -> GitStatusInfo:
        """Inspect Git repository state."""
        root = self.root_dir.resolve()
        
        # Check git availability & repo presence
        if not (root / ".git").exists() and not (root.parent / ".git").exists():
            return GitStatusInfo(is_git_repo=False)

        git_bin = shutil.which("git")
        if not git_bin:
            return GitStatusInfo(is_git_repo=False)

        try:
            # 1. Check if inside work tree
            check_res = subprocess.run(
                [git_bin, "rev-parse", "--is-inside-work-tree"],
                cwd=str(root),
                capture_output=True,
                text=True,
                timeout=2,
            )
            if check_res.returncode != 0 or check_res.stdout.strip() != "true":
                return GitStatusInfo(is_git_repo=False)

            # 2. Get Current Branch
            branch_res = subprocess.run(
                [git_bin, "branch", "--show-current"],
                cwd=str(root),
                capture_output=True,
                text=True,
                timeout=2,
            )
            branch = branch_res.stdout.strip() or "HEAD"

            # 3. Get Latest Commit Metadata
            log_res = subprocess.run(
                [git_bin, "log", "-1", "--format=%H|%s|%an"],
                cwd=str(root),
                capture_output=True,
                text=True,
                timeout=2,
            )
            commit_hash = ""
            commit_msg = ""
            commit_author = ""
            if log_res.returncode == 0 and log_res.stdout.strip():
                parts = log_res.stdout.strip().split("|", 2)
                if len(parts) >= 3:
                    commit_hash, commit_msg, commit_author = parts[0], parts[1], parts[2]
                elif len(parts) >= 1:
                    commit_hash = parts[0]

            # 4. Parse Status Porcelain for Changes
            status_res = subprocess.run(
                [git_bin, "status", "--porcelain"],
                cwd=str(root),
                capture_output=True,
                text=True,
                timeout=2,
            )

            modified_files: List[str] = []
            untracked_files: List[str] = []
            staged_files: List[str] = []

            if status_res.returncode == 0:
                for line in status_res.stdout.splitlines():
                    if len(line) < 3:
                        continue
                    code = line[:2]
                    file_path = line[3:].strip()
                    if code.startswith("??"):
                        untracked_files.append(file_path)
                    elif code[0] in ("M", "A", "D", "R", "C"):
                        staged_files.append(file_path)
                    elif code[1] in ("M", "D"):
                        modified_files.append(file_path)

            has_changes = bool(modified_files or untracked_files or staged_files)

            return GitStatusInfo(
                is_git_repo=True,
                branch=branch,
                latest_commit_hash=commit_hash,
                latest_commit_message=commit_msg,
                latest_commit_author=commit_author,
                modified_files=modified_files,
                untracked_files=untracked_files,
                staged_files=staged_files,
                has_uncommitted_changes=has_changes,
            )

        except Exception as e:
            logger.warning(f"Error inspecting git repository: {e}")
            return GitStatusInfo(is_git_repo=False)
