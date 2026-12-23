"""Text chunking with natural boundaries, overlap, and exact character offsets."""


def _find_split_point(text: str, start: int, target_end: int) -> int:
    """Look slightly backward from target_end to avoid cutting sentences or words."""
    min_split = start + int((target_end - start) * 0.6)
    window = text[min_split:target_end]

    # Prefer cleaner boundaries in order: paragraph -> newline -> sentence -> space.
    for separator in ("\n\n", "\n", ". ", "! ", "? "):
        pos = window.rfind(separator)
        if pos != -1:
            # Keep sentence punctuation with the current chunk; exclude trailing newline/space.
            return min_split + pos + (1 if separator in {". ", "! ", "? "} else 0)

    space_pos = window.rfind(" ")
    if space_pos != -1:
        return min_split + space_pos

    return target_end


def chunk_text(
    text: str,
    chunk_size: int = 400,
    chunk_overlap: int = 80,
) -> list[tuple[str, int, int]]:
    """Split text into overlapping chunks while tracking exact character offsets.

    Returns a list of (chunk_text, start_char, end_char) tuples where:
        text[start_char:end_char] == chunk_text
    """
    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than 0")
    if chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be >= 0 and less than chunk_size")

    text_len = len(text)
    if text_len == 0 or not text.strip():
        return []

    chunks: list[tuple[str, int, int]] = []
    start = 0

    while start < text_len:
        # Skip leading whitespace so the chunk offset starts on visible text.
        while start < text_len and text[start].isspace():
            start += 1
        if start >= text_len:
            break

        target_end = min(start + chunk_size, text_len)
        if target_end < text_len:
            end = _find_split_point(text, start, target_end)
        else:
            end = text_len

        # Trim trailing whitespace while keeping exact offsets into the source text.
        chunk_end = end
        while chunk_end > start and text[chunk_end - 1].isspace():
            chunk_end -= 1

        if chunk_end > start:
            chunks.append((text[start:chunk_end], start, chunk_end))

        if end >= text_len:
            break

        # Move backward by chunk_overlap to preserve context across chunk boundaries.
        next_start = max(end - chunk_overlap, start + 1)

        # If overlap landed in the middle of a word, nudge forward to the next word.
        if next_start < text_len and not text[next_start - 1].isspace() and not text[next_start].isspace():
            adjusted = next_start
            while adjusted < end and not text[adjusted].isspace():
                adjusted += 1
            if adjusted < end:
                next_start = adjusted

        start = next_start

    return chunks
