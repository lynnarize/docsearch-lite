"""Unit tests for BM25 ranking behavior."""

from src.bm25 import BM25Index


def test_bm25_ranks_more_relevant_document_first():
    index = BM25Index(chunk_size=300, chunk_overlap=50)
    index.add_document(
        "general.txt",
        "Every team follows engineering guidelines and reviews pull requests.",
    )
    index.add_document(
        "security.txt",
        "Security guidelines require offline deployment. Security audits check secrets and file limits.",
    )
    index.add_document(
        "leave.txt",
        "Karyawan dapat mengajukan cuti tahunan melalui portal internal.",
    )

    results = index.search("security guidelines", k=3)
    assert len(results) == 2
    assert results[0].file_name == "security.txt"
    assert results[0].score > results[1].score


def test_bm25_rare_term_beats_common_term():
    index = BM25Index(chunk_size=300, chunk_overlap=50)
    # "policy" appears in all 3 docs (low IDF), while "reimbursement" only appears in 1 doc (high IDF).
    index.add_document("doc1.txt", "Company policy policy policy for working hours.")
    index.add_document("doc2.txt", "Company policy for office attendance.")
    index.add_document("doc3.txt", "Company policy for reimbursement claims.")

    results = index.search("policy reimbursement", k=3)
    assert results[0].file_name == "doc3.txt"


def test_bm25_handles_indonesian_query():
    index = BM25Index(chunk_size=300, chunk_overlap=50)
    index.add_document(
        "cuti.txt",
        "Karyawan berhak mendapat cuti tahunan sebanyak 15 hari kerja setiap tahun.",
    )
    index.add_document(
        "klaim.txt",
        "Pengajuan reimbursement kuota internet wajib melampirkan kuitansi resmi.",
    )

    results = index.search("berapa hari cuti tahunan", k=5)
    assert len(results) == 1
    assert results[0].file_name == "cuti.txt"


def test_bm25_returns_empty_list_for_no_matches_or_empty_index():
    index = BM25Index()
    assert index.search("anything", k=5) == []

    index.add_document("note.txt", "Offline search engine in Python.")
    assert index.search("blockchain", k=5) == []
