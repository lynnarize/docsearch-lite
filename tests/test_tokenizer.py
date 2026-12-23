"""Unit tests for bilingual text tokenization."""

from src.tokenizer import tokenize


def test_english_case_punctuation_and_stopwords():
    tokens = tokenize("The Server is RUNNING, fast & offline!")
    assert tokens == ["server", "running", "fast", "offline"]


def test_indonesian_punctuation_and_reduplication():
    tokens = tokenize("Cuti tahunan adalah hak karyawan, termasuk hari-hari penting.")
    assert tokens == ["cuti", "tahunan", "hak", "karyawan", "termasuk", "hari", "hari", "penting"]


def test_stopword_removal_can_be_disabled():
    tokens = tokenize("The server di Jakarta", remove_stopwords=False)
    assert tokens == ["the", "server", "di", "jakarta"]


def test_stopword_only_query_falls_back_to_original_tokens():
    # Prevents returning zero tokens when a user searches only common words.
    assert tokenize("yang di dan") == ["yang", "di", "dan"]
    assert tokenize("to be or not") == ["not"]  # "not" is not a stopword
    assert tokenize("to be") == ["to", "be"]
