"""End-to-end API tests covering happy paths and error handling."""

from pathlib import Path

from fastapi.testclient import TestClient

from src.app import create_app
from src.config import Settings

SAMPLE_DIR = Path(__file__).resolve().parent.parent / "sample_data"


def _make_client(max_file_size_bytes: int = 1_048_576) -> TestClient:
    settings = Settings(
        chunk_size=400,
        chunk_overlap=80,
        max_file_size_bytes=max_file_size_bytes,
        max_top_k=50,
        remove_stopwords=True,
    )
    return TestClient(create_app(settings))


def test_health_starts_empty():
    client = _make_client()
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "documents_indexed": 0,
        "chunks_indexed": 0,
    }


def test_end_to_end_folder_ingest_search_and_get_document():
    client = _make_client()

    # 1. Ingest bilingual sample_data folder
    ingest_res = client.post("/ingest", json={"folder_path": str(SAMPLE_DIR)})
    assert ingest_res.status_code == 200
    ingest_body = ingest_res.json()
    assert ingest_body["documents_indexed"] == 6
    assert ingest_body["chunks_indexed"] >= 6

    # 2. Verify /health reflects indexed counts
    health_res = client.get("/health")
    assert health_res.status_code == 200
    assert health_res.json()["documents_indexed"] == 6
    assert health_res.json()["chunks_indexed"] == ingest_body["chunks_indexed"]

    # 3. English search
    en_res = client.get("/search", params={"q": "offline security secrets", "k": 3})
    assert en_res.status_code == 200
    en_data = en_res.json()
    assert en_data["total_results"] >= 1
    top_en = en_data["results"][0]
    assert top_en["file_name"] == "en_security_guidelines.txt"
    assert top_en["score"] > 0

    # 4. Bahasa Indonesia search
    id_res = client.get("/search", params={"q": "cuti tahunan 15 hari", "k": 3})
    assert id_res.status_code == 200
    id_data = id_res.json()
    assert id_data["total_results"] >= 1
    top_id = id_data["results"][0]
    assert top_id["file_name"] == "id_kebijakan_cuti.txt"

    # 5. Fetch full document and verify snippet character offsets match source text
    doc_res = client.get(f"/documents/{top_id['document_id']}")
    assert doc_res.status_code == 200
    doc_data = doc_res.json()
    assert doc_data["file_name"] == "id_kebijakan_cuti.txt"
    start = top_id["start_char"]
    end = top_id["end_char"]
    assert doc_data["text"][start:end] == top_id["snippet"]


def test_ingest_via_file_upload():
    client = _make_client()
    files = [
        ("files", ("hello.txt", b"FastAPI makes building offline HTTP APIs simple.", "text/plain")),
        ("files", ("catatan.md", b"Panduan singkat instalasi layanan pencarian lokal.", "text/markdown")),
    ]
    res = client.post("/ingest", files=files)
    assert res.status_code == 200
    assert res.json()["documents_indexed"] == 2

    search_res = client.get("/search", params={"q": "pencarian lokal", "k": 5})
    assert search_res.status_code == 200
    assert search_res.json()["results"][0]["file_name"] == "catatan.md"


def test_error_handling_for_invalid_inputs(tmp_path: Path):
    client = _make_client(max_file_size_bytes=50)

    # Empty query
    res = client.get("/search", params={"q": "   "})
    assert res.status_code == 400

    # Invalid k
    res = client.get("/search", params={"q": "test", "k": 0})
    assert res.status_code == 400
    res = client.get("/search", params={"q": "test", "k": 999})
    assert res.status_code == 400

    # Unknown document ID
    res = client.get("/documents/doc-999")
    assert res.status_code == 404

    # Non-existent folder
    res = client.post("/ingest", json={"folder_path": str(tmp_path / "does_not_exist")})
    assert res.status_code == 400

    # Oversized file (> 50 bytes)
    big_file = tmp_path / "huge.txt"
    big_file.write_text("x" * 100, encoding="utf-8")
    res = client.post("/ingest", json={"folder_path": str(tmp_path)})
    assert res.status_code == 413

    # Unreadable / binary file upload
    res = client.post(
        "/ingest",
        files=[("files", ("broken.txt", b"\xff\xfe\x00\x01binary", "application/octet-stream"))],
    )
    assert res.status_code == 400
    assert "binary" in res.json()["detail"].lower()

    # Unsupported file extension upload
    res = client.post(
        "/ingest",
        files=[("files", ("report.pdf", b"%PDF-1.4 fake", "application/pdf"))],
    )
    assert res.status_code == 400
    assert "unsupported file type" in res.json()["detail"].lower()

    # Oversized file upload (> 50 bytes)
    res = client.post(
        "/ingest",
        files=[("files", ("large.txt", b"a" * 60, "text/plain"))],
    )
    assert res.status_code == 413
    assert "exceeds maximum size" in res.json()["detail"].lower()
