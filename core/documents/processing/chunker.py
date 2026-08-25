"""Recursive Semantic Chunker for Documents, preserving headers, code blocks, and tables."""

import logging
import re
from typing import List, Optional
from ..models import DocumentContent, DocumentSection, ProcessedChunk

logger = logging.getLogger("raj.documents.chunker")


class RecursiveSemanticChunker:
    """Splits structured documents into retrieval chunks preserving semantic boundaries."""

    def __init__(
        self,
        target_chunk_tokens: int = 400,
        overlap_tokens: int = 50,
        chars_per_token: float = 4.0,
    ):
        self.target_chunk_chars = int(target_chunk_tokens * chars_per_token)
        self.overlap_chars = int(overlap_tokens * chars_per_token)
        self.chars_per_token = chars_per_token

    def chunk_document(self, doc: DocumentContent, document_id: str) -> List[ProcessedChunk]:
        """Convert a parsed DocumentContent into structured ProcessedChunk objects."""
        if not doc.sections and not doc.raw_text:
            return []

        chunks: List[ProcessedChunk] = []
        chunk_idx = 0

        # Process each semantic section
        for s_idx, section in enumerate(doc.sections):
            section_chunks = self._chunk_section(
                section=section,
                doc_title=doc.title,
                document_id=document_id,
                start_index=chunk_idx,
            )
            chunks.extend(section_chunks)
            chunk_idx += len(section_chunks)

        # Fallback if no sections were generated
        if not chunks and doc.raw_text:
            fallback_sec = DocumentSection(header=doc.title, content=doc.raw_text)
            chunks = self._chunk_section(fallback_sec, doc.title, document_id, 0)

        logger.debug(f"Generated {len(chunks)} chunks for document '{doc.file_name}'")
        return chunks

    def _chunk_section(
        self,
        section: DocumentSection,
        doc_title: str,
        document_id: str,
        start_index: int,
    ) -> List[ProcessedChunk]:
        """Split a section's text into bounded chunks with overlap."""
        header_path = f"{doc_title} > {section.header}" if doc_title != section.header else section.header
        text = section.content.strip()
        if not text:
            return []

        # If entire section fits within chunk limit, keep as single chunk
        if len(text) <= self.target_chunk_chars:
            token_count = max(1, int(len(text) / self.chars_per_token))
            return [
                ProcessedChunk(
                    document_id=document_id,
                    chunk_index=start_index,
                    header_path=header_path,
                    page=section.page,
                    content=text,
                    token_count=token_count,
                    metadata={"section_level": section.level},
                )
            ]

        # Break by paragraphs, code blocks, or sentences
        sub_blocks = self._split_by_blocks(text)
        current_chunk_parts: List[str] = []
        current_length = 0
        section_chunks: List[ProcessedChunk] = []
        current_idx = start_index

        for block in sub_blocks:
            block_len = len(block)

            if current_length + block_len > self.target_chunk_chars and current_chunk_parts:
                # Flush current chunk
                chunk_text = "\n\n".join(current_chunk_parts)
                token_count = max(1, int(len(chunk_text) / self.chars_per_token))
                section_chunks.append(
                    ProcessedChunk(
                        document_id=document_id,
                        chunk_index=current_idx,
                        header_path=header_path,
                        page=section.page,
                        content=chunk_text,
                        token_count=token_count,
                        metadata={"section_level": section.level},
                    )
                )
                current_idx += 1

                # Keep overlap from last block if available
                last_block = current_chunk_parts[-1]
                overlap_text = last_block[-self.overlap_chars :] if len(last_block) > self.overlap_chars else last_block
                current_chunk_parts = [overlap_text, block]
                current_length = len(overlap_text) + block_len
            else:
                current_chunk_parts.append(block)
                current_length += block_len

        # Flush final chunk
        if current_chunk_parts:
            chunk_text = "\n\n".join(current_chunk_parts)
            token_count = max(1, int(len(chunk_text) / self.chars_per_token))
            section_chunks.append(
                ProcessedChunk(
                    document_id=document_id,
                    chunk_index=current_idx,
                    header_path=header_path,
                    page=section.page,
                    content=chunk_text,
                    token_count=token_count,
                    metadata={"section_level": section.level},
                )
            )

        return section_chunks

    def _split_by_blocks(self, text: str) -> List[str]:
        """Split text while preserving code blocks and paragraph boundaries."""
        # Detect fenced code blocks
        blocks = []
        code_split = re.split(r"(```[\s\S]*?```)", text)

        for part in code_split:
            if not part.strip():
                continue
            if part.startswith("```"):
                blocks.append(part)
            else:
                # Split regular text by double newlines or sentences
                paragraphs = [p.strip() for p in part.split("\n\n") if p.strip()]
                blocks.extend(paragraphs)

        return blocks
