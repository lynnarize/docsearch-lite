"""Application configuration loaded from environment variables."""

from dataclasses import dataclass
import os


def _parse_bool(value: str) -> bool:
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    host: str = "0.0.0.0"
    port: int = 8000
    chunk_size: int = 400
    chunk_overlap: int = 80
    max_file_size_bytes: int = 1_048_576  # 1 MB
    max_top_k: int = 50
    remove_stopwords: bool = True


def load_settings() -> Settings:
    """Read settings from environment variables with safe defaults."""
    chunk_size = int(os.getenv("CHUNK_SIZE", "400"))
    chunk_overlap = int(os.getenv("CHUNK_OVERLAP", "80"))

    if chunk_size <= 0:
        raise ValueError("CHUNK_SIZE must be greater than 0")
    if chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError("CHUNK_OVERLAP must be >= 0 and less than CHUNK_SIZE")

    return Settings(
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", "8000")),
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        max_file_size_bytes=int(os.getenv("MAX_FILE_SIZE_BYTES", "1048576")),
        max_top_k=int(os.getenv("MAX_TOP_K", "50")),
        remove_stopwords=_parse_bool(os.getenv("REMOVE_STOPWORDS", "true")),
    )
