"""Sandboxed Terminal Execution Engine with Whitelist Enforcement and Timeout Safety."""

import asyncio
import logging
from pathlib import Path
import shlex
import shutil
import sys
import time
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger("raj.tools.terminal")

# Strictly allowed executables
ALLOWED_COMMANDS = {
    "python",
    "python3",
    "pip",
    "pip3",
    "git",
    "pytest",
    "ls",
    "cat",
    "mkdir",
    "echo",
}

# Forbidden shell meta-characters when given as raw strings
FORBIDDEN_PATTERNS = [
    "|",
    ">",
    "<",
    "&",
    ";",
    "$(",
    "`",
    "\n",
    "\r",
    "..",  # Prevent directory traversal
]


class TerminalSecurityError(Exception):
    """Raised when a command violates sandboxing or whitelist constraints."""
    pass


class SandboxedTerminal:
    """Safely executes whitelisted CLI commands within the RAJ OS workspace."""

    def __init__(self, workspace: Optional[Path | str] = None, default_timeout: float = 30.0):
        self.workspace = Path(workspace or Path.cwd()).resolve()
        self.default_timeout = default_timeout

    def validate_command(self, raw_command: str | List[str]) -> Tuple[str, List[str]]:
        """
        Validate and tokenize command.
        Returns: (binary_name, parsed_args)
        """
        if isinstance(raw_command, list):
            args = list(raw_command)
        else:
            cmd_str = raw_command.strip()
            # Check forbidden shell characters
            for pattern in FORBIDDEN_PATTERNS:
                if pattern in cmd_str:
                    raise TerminalSecurityError(
                        f"Command contains forbidden character or sequence: '{pattern}'"
                    )
            try:
                args = shlex.split(cmd_str)
            except ValueError as e:
                raise TerminalSecurityError(f"Malformed command syntax: {e}")

        if not args:
            raise TerminalSecurityError("Empty command string provided.")

        binary = args[0]
        binary_name = Path(binary).name

        # 1. Whitelist Check
        if binary_name not in ALLOWED_COMMANDS:
            raise TerminalSecurityError(
                f"Command '{binary_name}' is not in the approved sandbox whitelist: {sorted(list(ALLOWED_COMMANDS))}"
            )

        # 2. Path Traversal Check on Arguments
        for arg in args[1:]:
            if ".." in arg:
                raise TerminalSecurityError(f"Path traversal ('..') blocked in argument: '{arg}'")
            # If argument is an absolute path, verify it is inside the workspace or python runtime
            if arg.startswith("/") or arg.startswith("~"):
                resolved_arg = Path(arg).expanduser().resolve()
                if not (
                    str(resolved_arg).startswith(str(self.workspace))
                    or ".venv" in str(resolved_arg)
                    or "python" in str(resolved_arg).lower()
                ):
                    raise TerminalSecurityError(
                        f"Absolute path '{arg}' is outside the authorized workspace: {self.workspace}"
                    )

        # 3. Resolve executable path safely
        executable = self._resolve_executable(binary_name)
        args[0] = executable

        return binary_name, args

    def _resolve_executable(self, binary_name: str) -> str:
        """Resolve executable from workspace venv, system PATH, or sys.executable."""
        # 1. Check workspace .venv/bin
        venv_bin = self.workspace / ".venv" / "bin" / binary_name
        if venv_bin.exists() and venv_bin.is_file():
            return str(venv_bin)

        # 2. Check project root .venv if workspace is a subdirectory
        root_venv = Path.cwd() / ".venv" / "bin" / binary_name
        if root_venv.exists() and root_venv.is_file():
            return str(root_venv)

        # 3. If python/python3, fallback to sys.executable
        if binary_name in ("python", "python3"):
            return sys.executable

        # 4. Lookup via shutil.which
        which_path = shutil.which(binary_name)
        if which_path:
            return which_path

        return binary_name

    async def execute(
        self,
        command: str | List[str],
        timeout: Optional[float] = None,
        custom_cwd: Optional[Path | str] = None,
    ) -> Dict[str, Any]:
        """
        Execute a whitelisted command inside the workspace sandbox.
        """
        timeout_val = timeout or self.default_timeout
        cwd_path = Path(custom_cwd or self.workspace).resolve()

        # Validate security constraints
        binary_name, cmd_args = self.validate_command(command)

        start_time = time.time()
        process = None

        try:
            process = await asyncio.create_subprocess_exec(
                *cmd_args,
                cwd=str(cwd_path),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            # Wait for execution with timeout
            stdout_bytes, stderr_bytes = await asyncio.wait_for(
                process.communicate(), timeout=timeout_val
            )

            duration_ms = int((time.time() - start_time) * 1000)
            exit_code = process.returncode or 0

            stdout_text = stdout_bytes.decode("utf-8", errors="replace")
            stderr_text = stderr_bytes.decode("utf-8", errors="replace")

            return {
                "command": " ".join(cmd_args) if isinstance(command, str) else str(command),
                "binary": binary_name,
                "exit_code": exit_code,
                "stdout": stdout_text,
                "stderr": stderr_text,
                "duration_ms": duration_ms,
                "status": "success" if exit_code == 0 else "failed",
                "timed_out": False,
            }

        except asyncio.TimeoutError:
            duration_ms = int((time.time() - start_time) * 1000)
            if process:
                try:
                    process.kill()
                    await process.wait()
                except Exception as cleanup_err:
                    logger.warning(f"Error terminating timed out process: {cleanup_err}")

            return {
                "command": str(command),
                "binary": binary_name,
                "exit_code": -1,
                "stdout": "",
                "stderr": f"Execution timed out after {timeout_val} seconds.",
                "duration_ms": duration_ms,
                "status": "timeout",
                "timed_out": True,
            }

        except Exception as e:
            duration_ms = int((time.time() - start_time) * 1000)
            return {
                "command": str(command),
                "binary": binary_name,
                "exit_code": 1,
                "stdout": "",
                "stderr": str(e),
                "duration_ms": duration_ms,
                "status": "error",
                "timed_out": False,
            }
