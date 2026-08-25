"""Base abstract parser interface for all document formats."""

from abc import ABC, abstractmethod
import logging
from pathlib import Path
from typing import Optional
from ..models import DocumentContent, DocumentType

logger = logging.getLogger("raj.documents.parsers")


class BaseDocumentParser(ABC):
    """Abstract parser guaranteeing safe extraction across all document formats."""

    MAX_FILE_SIZE_BYTES = 50 * 1024 * 1024  # 50MB safety limit

    @abstractmethod
    def supports(self, file_path: Path) -> bool:
        """Return True if this parser handles the given file type."""
        pass

    @abstractmethod
    async def parse(self, file_path: Path) -> DocumentContent:
        """Parse file into structured DocumentContent without crashing."""
        pass

    def check_size_limit(self, file_path: Path) -> Optional[str]:
        """Check if file exceeds max safety limit."""
        try:
            size = file_path.stat().st_size
            if size > self.MAX_FILE_SIZE_BYTES:
                return f"File size ({size / (1024*1024):.1f}MB) exceeds 50MB safety limit"
        except Exception as e:
            return f"Cannot stat file: {e}"
        return None

    def read_text_safe(self, file_path: Path) -> str:
        """Safely read text with multi-encoding fallback."""
        raw = file_path.read_bytes()
        for enc in ("utf-8", "utf-8-sig", "latin-1", "cp1252", "utf-16"):
            try:
                return raw.decode(enc)
            except UnicodeDecodeError:
                continue
        return raw.decode("utf-8", errors="replace")
