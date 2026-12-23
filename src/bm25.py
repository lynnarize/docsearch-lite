"""In-memory BM25 search index for chunked text documents."""

from collections import Counter
from datetime import datetime, timezone
import math

from src.chunker import chunk_text
from src.models import Chunk, Document, SearchResult
from src.tokenizer import tokenize


class BM25Index:
    """Simple, offline Okapi BM25 search index.

    Scoring formula for a query term t in chunk d:
        IDF(t)   = log(((N - df + 0.5) / (df + 0.5)) + 1)
        score(t) = IDF(t) * (tf * (k1 + 1)) / (tf + k1 * (1 - b + b * (dl / avgdl)))

    Where:
        N     = total number of indexed chunks
        df    = number of chunks containing term t
        tf    = count of term t inside chunk d
        dl    = token length of chunk d
        avgdl = average token length across all chunks
    """

    def __init__(
        self,
        chunk_size: int = 400,
        chunk_overlap: int = 80,
        remove_stopwords: bool = True,
        k1: float = 1.5,
        b: float = 0.75,
    ) -> None:
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.remove_stopwords = remove_stopwords
        self.k1 = k1
        self.b = b

        self._documents: dict[str, Document] = {}
        self._chunks: list[Chunk] = []
        self._chunk_term_counts: list[Counter[str]] = []
        self._doc_freq: Counter[str] = Counter()
        self._total_tokens: int = 0
        self._next_doc_num: int = 1

    def clear(self) -> None:
        """Reset the index to an empty state."""
        self._documents.clear()
        self._chunks.clear()
        self._chunk_term_counts.clear()
        self._doc_freq.clear()
        self._total_tokens = 0
        self._next_doc_num = 1

    def add_document(self, file_name: str, text: str) -> Document:
        """Split a document into chunks and add them to the BM25 index."""
        doc_id = f"doc-{self._next_doc_num}"
        self._next_doc_num += 1

        raw_chunks = chunk_text(
            text=text,
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
        )

        created_chunks = 0
        for idx, (chunk_str, start_char, end_char) in enumerate(raw_chunks, start=1):
            tokens = tuple(tokenize(chunk_str, remove_stopwords=self.remove_stopwords))
            chunk = Chunk(
                chunk_id=f"{doc_id}-chunk-{idx}",
                document_id=doc_id,
                file_name=file_name,
                text=chunk_str,
                start_char=start_char,
                end_char=end_char,
                tokens=tokens,
            )
            term_counts = Counter(tokens)

            self._chunks.append(chunk)
            self._chunk_term_counts.append(term_counts)
            self._total_tokens += len(tokens)
            for term in term_counts:
                self._doc_freq[term] += 1
            created_chunks += 1

        doc = Document(
            id=doc_id,
            file_name=file_name,
            text=text,
            char_count=len(text),
            chunk_count=created_chunks,
            created_at=datetime.now(timezone.utc).isoformat(),
        )
        self._documents[doc_id] = doc
        return doc

    def get_document(self, document_id: str) -> Document | None:
        """Return a stored document by its ID, or None if not found."""
        return self._documents.get(document_id)

    def stats(self) -> dict[str, int]:
        """Return current index size metrics."""
        return {
            "documents_indexed": len(self._documents),
            "chunks_indexed": len(self._chunks),
        }

    def search(self, query: str, k: int = 5) -> list[SearchResult]:
        """Return the top-k chunks ranked by BM25 relevance score."""
        if not self._chunks or k <= 0:
            return []

        query_tokens = tokenize(query, remove_stopwords=self.remove_stopwords)
        if not query_tokens:
            return []

        # Deduplicate query terms so repeated words in a query don't distort scoring.
        unique_query_terms = list(dict.fromkeys(query_tokens))
        total_chunks = len(self._chunks)
        avg_chunk_len = self._total_tokens / total_chunks if self._total_tokens > 0 else 1.0

        scored_results: list[SearchResult] = []

        for chunk, term_counts in zip(self._chunks, self._chunk_term_counts):
            if not chunk.tokens:
                continue

            chunk_len = len(chunk.tokens)
            score = 0.0

            for term in unique_query_terms:
                tf = term_counts.get(term, 0)
                if tf == 0:
                    continue

                df = self._doc_freq[term]
                idf = math.log(((total_chunks - df + 0.5) / (df + 0.5)) + 1.0)
                numerator = tf * (self.k1 + 1.0)
                denominator = tf + self.k1 * (1.0 - self.b + self.b * (chunk_len / avg_chunk_len))
                score += idf * (numerator / denominator)

            if score > 0.0:
                scored_results.append(
                    SearchResult(
                        document_id=chunk.document_id,
                        file_name=chunk.file_name,
                        chunk_id=chunk.chunk_id,
                        snippet=chunk.text,
                        score=round(score, 4),
                        start_char=chunk.start_char,
                        end_char=chunk.end_char,
                    )
                )

        scored_results.sort(key=lambda r: (-r.score, r.document_id, r.start_char))
        return scored_results[:k]
