from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable

from .parsers import ParsedDocument


@dataclass
class DocumentChunk:
    chunk_id: str
    source_id: str
    filename: str
    file_type: str
    locator: str
    text: str


def _split_long_text(text: str, max_chars: int, overlap: int) -> list[str]:
    text = text.strip()
    if len(text) <= max_chars:
        return [text] if text else []
    parts: list[str] = []
    cursor = 0
    while cursor < len(text):
        end = min(cursor + max_chars, len(text))
        if end < len(text):
            # Prefer ending at a paragraph or sentence boundary, without producing tiny chunks.
            boundary = max(text.rfind("\n", cursor + max_chars // 2, end), text.rfind(". ", cursor + max_chars // 2, end))
            if boundary > cursor:
                end = boundary + (1 if text[boundary] == "\n" else 2)
        piece = text[cursor:end].strip()
        if piece:
            parts.append(piece)
        if end >= len(text):
            break
        cursor = max(cursor + 1, end - overlap)
    return parts


def make_chunks(documents: Iterable[ParsedDocument], max_chars: int = 1800, overlap: int = 220) -> list[DocumentChunk]:
    chunks: list[DocumentChunk] = []
    source_counter = 0
    chunk_counter = 0
    for doc in documents:
        source_counter += 1
        source_id = f"S{source_counter}"
        for section in doc.sections:
            for part_no, piece in enumerate(_split_long_text(section.text, max_chars, overlap), start=1):
                chunk_counter += 1
                locator = section.locator
                if len(_split_long_text(section.text, max_chars, overlap)) > 1:
                    locator = f"{locator}, part {part_no}"
                chunks.append(DocumentChunk(
                    chunk_id=f"C{chunk_counter}",
                    source_id=source_id,
                    filename=doc.filename,
                    file_type=doc.file_type,
                    locator=locator,
                    text=piece,
                ))
    return chunks
