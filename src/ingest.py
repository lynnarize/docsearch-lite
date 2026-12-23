"""Helpers for safely loading and validating text documents."""

from pathlib import Path

ALLOWED_EXTENSIONS = {".txt", ".md"}


class IngestError(Exception):
    """Raised when an input folder or file cannot be safely ingested."""

    def __init__(self, status_code: int, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.message = message


def validate_and_decode_bytes(
    file_name: str,
    raw_bytes: bytes,
    max_file_size_bytes: int,
) -> str:
    """Validate extension, size, and UTF-8 readability of a single file."""
    suffix = Path(file_name).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        allowed = ", ".join(sorted(ALLOWED_EXTENSIONS))
        raise IngestError(
            400,
            f"Unsupported file type for '{file_name}'. Allowed extensions: {allowed}.",
        )

    if len(raw_bytes) > max_file_size_bytes:
        raise IngestError(
            413,
            f"File '{file_name}' exceeds maximum size of {max_file_size_bytes} bytes.",
        )

    if b"\x00" in raw_bytes:
        raise IngestError(
            400,
            f"File '{file_name}' appears to be a binary file, not plain text.",
        )

    try:
        text = raw_bytes.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise IngestError(
            400,
            f"File '{file_name}' is not valid UTF-8 text.",
        ) from exc

    if not text.strip():
        raise IngestError(400, f"File '{file_name}' is empty.")

    return text


def load_documents_from_folder(
    folder_path: str,
    max_file_size_bytes: int,
) -> list[tuple[str, str]]:
    """Read and validate all supported text files (.txt, .md) from a folder."""
    if not folder_path or not folder_path.strip():
        raise IngestError(400, "'folder_path' must not be empty.")

    root = Path(folder_path)
    if not root.exists():
        raise IngestError(400, f"Folder '{folder_path}' does not exist.")
    if not root.is_dir():
        raise IngestError(400, f"Path '{folder_path}' is not a directory.")

    files = sorted(
        entry
        for entry in root.iterdir()
        if entry.is_file() and entry.suffix.lower() in ALLOWED_EXTENSIONS
    )
    if not files:
        raise IngestError(
            400,
            f"No supported text files (.txt, .md) found in '{folder_path}'.",
        )

    documents: list[tuple[str, str]] = []
    for file_path in files:
        try:
            # Check file size before reading the whole file into memory.
            file_size = file_path.stat().st_size
            if file_size > max_file_size_bytes:
                raise IngestError(
                    413,
                    f"File '{file_path.name}' exceeds maximum size of {max_file_size_bytes} bytes.",
                )
            raw_bytes = file_path.read_bytes()
        except IngestError:
            raise
        except OSError as exc:
            raise IngestError(
                400,
                f"Could not read file '{file_path.name}': {exc}",
            ) from exc

        text = validate_and_decode_bytes(
            file_name=file_path.name,
            raw_bytes=raw_bytes,
            max_file_size_bytes=max_file_size_bytes,
        )
        documents.append((file_path.name, text))

    return documents
