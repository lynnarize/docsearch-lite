"""Unit tests for text chunking and exact character offsets."""

import pytest

from src.chunker import chunk_text


def test_empty_or_whitespace_text_returns_no_chunks():
    assert chunk_text("") == []
    assert chunk_text("   \n\t  ") == []


def test_short_text_returns_single_chunk_with_exact_offsets():
    text = "  Hello world from Jakarta.  "
    chunks = chunk_text(text, chunk_size=100, chunk_overlap=20)
    assert len(chunks) == 1
    chunk_str, start, end = chunks[0]
    assert chunk_str == "Hello world from Jakarta."
    assert text[start:end] == chunk_str


def test_long_text_splits_into_overlapping_chunks_with_exact_offsets():
    text = (
        "First sentence explains our remote work policy in detail. "
        "Second sentence covers core collaboration hours in WIB. "
        "Third sentence describes home office equipment allowance. "
        "Fourth sentence summarizes expense ticket submission rules."
    )
    chunks = chunk_text(text, chunk_size=100, chunk_overlap=30)

    assert len(chunks) >= 3
    for chunk_str, start, end in chunks:
        # Critical invariant: offsets must slice back to the exact chunk snippet.
        assert text[start:end] == chunk_str
        assert len(chunk_str) <= 100

    # Consecutive chunks should overlap in character positions.
    for (_, _, prev_end), (_, next_start, _) in zip(chunks, chunks[1:]):
        assert next_start < prev_end


def test_text_without_spaces_still_terminates_cleanly():
    text = "a" * 250
    chunks = chunk_text(text, chunk_size=100, chunk_overlap=20)
    assert len(chunks) >= 3
    for chunk_str, start, end in chunks:
        assert text[start:end] == chunk_str


def test_invalid_chunk_parameters_raise_value_error():
    with pytest.raises(ValueError):
        chunk_text("hello", chunk_size=0, chunk_overlap=0)
    with pytest.raises(ValueError):
        chunk_text("hello", chunk_size=100, chunk_overlap=100)
    with pytest.raises(ValueError):
        chunk_text("hello", chunk_size=100, chunk_overlap=-1)
