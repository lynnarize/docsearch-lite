"""Bilingual (English + Bahasa Indonesia) text normalization and tokenization."""

import re
import unicodedata

# Matches ASCII letters and digits. Splitting on punctuation naturally splits
# hyphenated Indonesian reduplications (e.g., "buku-buku" -> ["buku", "buku"]).
TOKEN_PATTERN = re.compile(r"[a-z0-9]+")

ENGLISH_STOPWORDS = frozenset(
    {
        "a", "an", "and", "are", "as", "at", "be", "by", "for", "from",
        "has", "have", "in", "is", "it", "of", "on", "or", "that", "the",
        "this", "to", "was", "were", "will", "with",
    }
)

INDONESIAN_STOPWORDS = frozenset(
    {
        "ada", "adalah", "akan", "atau", "dalam", "dan", "dari", "dengan",
        "di", "ini", "itu", "juga", "ke", "pada", "para", "sebagai",
        "tersebut", "untuk", "yang",
    }
)

BILINGUAL_STOPWORDS = ENGLISH_STOPWORDS | INDONESIAN_STOPWORDS


def tokenize(text: str, remove_stopwords: bool = True) -> list[str]:
    """Normalize text and split it into lowercase alphanumeric tokens.

    Works consistently for both English and Bahasa Indonesia.
    If stopword removal removes every token (e.g., a query like "to be"),
    we fall back to the original tokens so the query still remains searchable.
    """
    normalized = unicodedata.normalize("NFKC", text).lower()
    tokens = TOKEN_PATTERN.findall(normalized)

    if not remove_stopwords:
        return tokens

    filtered = [token for token in tokens if token not in BILINGUAL_STOPWORDS]
    return filtered if filtered else tokens
