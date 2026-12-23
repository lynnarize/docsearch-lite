"""Core data models for documents, chunks, and search results."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Document:
    id: str
    file_name: str
    text: str
    char_count: int
    chunk_count: int
    created_at: str


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    document_id: str
    file_name: str
    text: str
    start_char: int
    end_char: int
    tokens: tuple[str, ...]


@dataclass(frozen=True)
class SearchResult:
    document_id: str
    file_name: str
    chunk_id: str
    snippet: str
    score: float
    start_char: int
    end_char: int
