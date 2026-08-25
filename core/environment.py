"""Environment Awareness Subsystem for RAJ OS.

Detects host hardware, Apple Silicon capabilities, local AI runtime (Ollama),
installed tools, and runtime limitations.
"""

import os
import platform
import shutil
import subprocess
from typing import Any, Dict, List, Optional
import httpx
from pydantic import BaseModel, Field


class HardwareInfo(BaseModel):
    os_name: str
    os_version: str
    architecture: str
    cpu_count: int
    is_apple_silicon: bool
    metal_supported: bool
    total_memory_gb: Optional[float] = None


class OllamaRuntimeInfo(BaseModel):
    is_running: bool = False
    endpoint: str = "http://localhost:11434"
    available_models: List[str] = Field(default_factory=list)
    version: Optional[str] = None


class ToolAvailability(BaseModel):
    git: bool = False
    python: bool = False
    node: bool = False
    docker: bool = False
    sqlite3: bool = False
    zsh: bool = False
    curl: bool = False
    custom_tools: Dict[str, bool] = Field(default_factory=dict)


class EnvironmentProfile(BaseModel):
    hardware: HardwareInfo
    ollama: OllamaRuntimeInfo
    tools: ToolAvailability
    is_sandboxed: bool = False
    working_directory: str = ""

    def summary(self) -> str:
        hw = self.hardware
        ollama_status = (
            f"Online ({len(self.ollama.available_models)} models)"
            if self.ollama.is_running
            else "Offline"
        )
        return (
            f"OS: {hw.os_name} {hw.os_version} ({hw.architecture}) | "
            f"CPUs: {hw.cpu_count} | Apple Silicon: {hw.is_apple_silicon} | "
            f"Ollama: {ollama_status} | Sandboxed: {self.is_sandboxed}"
        )


class EnvironmentScanner:
    """Probes the host system to construct an EnvironmentProfile."""

    def __init__(self, ollama_endpoint: str = "http://localhost:11434"):
        self.ollama_endpoint = ollama_endpoint

    def scan_hardware(self) -> HardwareInfo:
        os_name = platform.system()
        os_version = platform.release()
        arch = platform.machine()
        cpu_count = os.cpu_count() or 1
        is_apple_silicon = (os_name == "Darwin") and (arch in ("arm64", "aarch64"))
        metal_supported = is_apple_silicon

        total_memory_gb: Optional[float] = None
        if os_name == "Darwin":
            try:
                res = subprocess.run(
                    ["sysctl", "-n", "hw.memsize"],
                    capture_output=True,
                    text=True,
                    timeout=2,
                )
                if res.returncode == 0 and res.stdout.strip().isdigit():
                    total_memory_gb = round(int(res.stdout.strip()) / (1024**3), 1)
            except Exception:
                pass

        return HardwareInfo(
            os_name=os_name,
            os_version=os_version,
            architecture=arch,
            cpu_count=cpu_count,
            is_apple_silicon=is_apple_silicon,
            metal_supported=metal_supported,
            total_memory_gb=total_memory_gb,
        )

    def scan_tools(self) -> ToolAvailability:
        return ToolAvailability(
            git=shutil.which("git") is not None,
            python=shutil.which("python3") is not None or shutil.which("python") is not None,
            node=shutil.which("node") is not None,
            docker=shutil.which("docker") is not None,
            sqlite3=shutil.which("sqlite3") is not None,
            zsh=shutil.which("zsh") is not None,
            curl=shutil.which("curl") is not None,
        )

    async def scan_ollama(self) -> OllamaRuntimeInfo:
        try:
            async with httpx.AsyncClient(timeout=1.5) as client:
                resp = await client.get(f"{self.ollama_endpoint}/api/tags")
                if resp.status_code == 200:
                    data = resp.json()
                    models = [m.get("name", "") for m in data.get("models", [])]
                    return OllamaRuntimeInfo(
                        is_running=True,
                        endpoint=self.ollama_endpoint,
                        available_models=models,
                    )
        except Exception:
            pass

        return OllamaRuntimeInfo(
            is_running=False,
            endpoint=self.ollama_endpoint,
            available_models=[],
        )

    async def scan(self) -> EnvironmentProfile:
        hw = self.scan_hardware()
        tools = self.scan_tools()
        ollama = await self.scan_ollama()
        is_sandboxed = os.environ.get("SANDBOX_ENABLED", "0") in ("1", "true", "True")
        cwd = os.getcwd()

        return EnvironmentProfile(
            hardware=hw,
            ollama=ollama,
            tools=tools,
            is_sandboxed=is_sandboxed,
            working_directory=cwd,
        )
