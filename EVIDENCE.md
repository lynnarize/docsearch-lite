# Verification Evidence

This file records actual test output and live HTTP requests/responses executed locally against DocSearch Lite.

---

## 1. Automated Test Suite (`make test`)

Command:

```bash
make test
```

Output:

```text
.venv/bin/python -m pytest -v
============================= test session starts ==============================
platform darwin -- Python 3.14.7, pytest-9.2.0, pluggy-1.7.0 -- <repo>/.venv/bin/python
cachedir: .pytest_cache
rootdir: <repo>
plugins: anyio-4.16.0
collecting ...
collected 17 items

tests/test_api.py::test_health_starts_empty PASSED                       [  5%]
tests/test_api.py::test_end_to_end_folder_ingest_search_and_get_document PASSED [ 11%]
tests/test_api.py::test_ingest_via_file_upload PASSED                    [ 17%]
tests/test_api.py::test_error_handling_for_invalid_inputs PASSED         [ 23%]
tests/test_bm25.py::test_bm25_ranks_more_relevant_document_first PASSED  [ 29%]
tests/test_bm25.py::test_bm25_rare_term_beats_common_term PASSED         [ 35%]
tests/test_bm25.py::test_bm25_handles_indonesian_query PASSED            [ 41%]
tests/test_bm25.py::test_bm25_returns_empty_list_for_no_matches_or_empty_index PASSED [ 47%]
tests/test_chunker.py::test_empty_or_whitespace_text_returns_no_chunks PASSED [ 52%]
tests/test_chunker.py::test_short_text_returns_single_chunk_with_exact_offsets PASSED [ 58%]
tests/test_chunker.py::test_long_text_splits_into_overlapping_chunks_with_exact_offsets PASSED [ 64%]
tests/test_chunker.py::test_text_without_spaces_still_terminates_cleanly PASSED [ 70%]
tests/test_chunker.py::test_invalid_chunk_parameters_raise_value_error PASSED [ 76%]
tests/test_tokenizer.py::test_english_case_punctuation_and_stopwords PASSED [ 82%]
tests/test_tokenizer.py::test_indonesian_punctuation_and_reduplication PASSED [ 88%]
tests/test_tokenizer.py::test_stopword_removal_can_be_disabled PASSED    [ 94%]
tests/test_tokenizer.py::test_stopword_only_query_falls_back_to_original_tokens PASSED [100%]

======================== 17 passed, 1 warning in 0.16s =========================
```

---

## 2. Live API Verification (`curl`)

Server started with `make run` on `http://127.0.0.1:8000`.

### `GET /health` (before ingestion)

```bash
curl -s http://127.0.0.1:8000/health | python3 -m json.tool
```

```json
{
    "status": "ok",
    "documents_indexed": 0,
    "chunks_indexed": 0
}
```

### `POST /ingest` (folder path)

```bash
curl -s -X POST http://127.0.0.1:8000/ingest \
  -H "Content-Type: application/json" \
  -d '{"folder_path": "sample_data"}' | python3 -m json.tool
```

```json
{
    "documents_indexed": 6,
    "chunks_indexed": 18,
    "total_documents": 6,
    "total_chunks": 18,
    "document_ids": [
        "doc-1",
        "doc-2",
        "doc-3",
        "doc-4",
        "doc-5",
        "doc-6"
    ]
}
```

### `GET /health` (after ingestion)

```bash
curl -s http://127.0.0.1:8000/health | python3 -m json.tool
```

```json
{
    "status": "ok",
    "documents_indexed": 6,
    "chunks_indexed": 18
}
```

### `GET /search` (English query)

```bash
curl -s "http://127.0.0.1:8000/search?q=offline+security+secrets&k=2" | python3 -m json.tool
```

```json
{
    "query": "offline security secrets",
    "k": 2,
    "total_results": 2,
    "results": [
        {
            "document_id": "doc-3",
            "file_name": "en_security_guidelines.txt",
            "chunk_id": "doc-3-chunk-1",
            "snippet": "On-Premise Security Guidelines\n\nNusantara Tech deploys document intelligence software inside customer private networks. Production services must run completely offline without calling external cloud APIs, third-party analytics, or hosted AI models.",
            "score": 4.6104,
            "start_char": 0,
            "end_char": 248
        },
        {
            "document_id": "doc-3",
            "file_name": "en_security_guidelines.txt",
            "chunk_id": "doc-3-chunk-2",
            "snippet": "without calling external cloud APIs, third-party analytics, or hosted AI models.\n\nSecrets such as database passwords, TLS private keys, and signing tokens must never be committed to Git repositories. Always load sensitive configuration from environment variables or a local secrets manager, and keep a sanitized .env.example template in version control.",
            "score": 2.7928,
            "start_char": 168,
            "end_char": 521
        }
    ]
}
```

### `GET /search` (Bahasa Indonesia query)

```bash
curl -s "http://127.0.0.1:8000/search?q=cuti+tahunan+hari+kerja&k=2" | python3 -m json.tool
```

```json
{
    "query": "cuti tahunan hari kerja",
    "k": 2,
    "total_results": 2,
    "results": [
        {
            "document_id": "doc-4",
            "file_name": "id_kebijakan_cuti.txt",
            "chunk_id": "doc-4-chunk-3",
            "snippet": "apabila cuti sakit berlangsung lebih dari 2 hari kerja berturut-turut.\n\nSisa cuti tahunan maksimal 5 hari dapat dibawa ke kuartal pertama tahun berikutnya. Hari libur nasional dan cuti bersama mengikuti kalender resmi pemerintah Indonesia tanpa mengurangi jatah cuti tahunan pribadi.",
            "score": 9.0238,
            "start_char": 450,
            "end_char": 733
        },
        {
            "document_id": "doc-4",
            "file_name": "id_kebijakan_cuti.txt",
            "chunk_id": "doc-4-chunk-1",
            "snippet": "Kebijakan Cuti Karyawan Nusantara Tech\n\nSetiap karyawan penuh waktu berhak mendapatkan cuti tahunan sebanyak 15 hari kerja per tahun kalender. Pengajuan cuti tahunan sebaiknya dikirimkan minimal 5 hari kerja sebelumnya melalui portal internal agar tim dapat mengatur pembagian tugas dan jadwal rilis.",
            "score": 8.7166,
            "start_char": 0,
            "end_char": 300
        }
    ]
}
```

### `GET /documents/{id}`

```bash
curl -s http://127.0.0.1:8000/documents/doc-4 | python3 -m json.tool
```

```json
{
    "id": "doc-4",
    "file_name": "id_kebijakan_cuti.txt",
    "char_count": 734,
    "chunk_count": 3,
    "created_at": "2026-12-22T02:18:12.922460+00:00",
    "text": "Kebijakan Cuti Karyawan Nusantara Tech\n\nSetiap karyawan penuh waktu berhak mendapatkan cuti tahunan sebanyak 15 hari kerja per tahun kalender. Pengajuan cuti tahunan sebaiknya dikirimkan minimal 5 hari kerja sebelumnya melalui portal internal agar tim dapat mengatur pembagian tugas dan jadwal rilis.\n\nUntuk cuti sakit, karyawan cukup memberi kabar kepada manajer dan tim di pagi hari sebelum rapat harian dimulai. Surat keterangan dokter diperlukan apabila cuti sakit berlangsung lebih dari 2 hari kerja berturut-turut.\n\nSisa cuti tahunan maksimal 5 hari dapat dibawa ke kuartal pertama tahun berikutnya. Hari libur nasional dan cuti bersama mengikuti kalender resmi pemerintah Indonesia tanpa mengurangi jatah cuti tahunan pribadi.\n"
}
```

### Error Handling Examples

```bash
# Empty query -> HTTP 400
curl -s -w "\nHTTP %{http_code}\n" "http://127.0.0.1:8000/search?q="
```

```text
{"detail":"Query parameter 'q' must not be empty."}
HTTP 400
```

```bash
# Unknown document ID -> HTTP 404
curl -s -w "\nHTTP %{http_code}\n" "http://127.0.0.1:8000/documents/doc-999"
```

```text
{"detail":"Document 'doc-999' not found."}
HTTP 404
```
