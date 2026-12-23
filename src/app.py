"""FastAPI HTTP service for DocSearch Lite."""

from fastapi import FastAPI, HTTPException, Query, Request
from starlette.datastructures import UploadFile

from src.bm25 import BM25Index
from src.config import Settings, load_settings
from src.ingest import (
    IngestError,
    load_documents_from_folder,
    validate_and_decode_bytes,
)


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure the FastAPI application."""
    cfg = settings or load_settings()
    index = BM25Index(
        chunk_size=cfg.chunk_size,
        chunk_overlap=cfg.chunk_overlap,
        remove_stopwords=cfg.remove_stopwords,
    )

    api = FastAPI(
        title="DocSearch Lite",
        description="Offline bilingual document search service using BM25.",
        version="1.0.0",
    )

    @api.get("/health")
    def health() -> dict[str, object]:
        stats = index.stats()
        return {
            "status": "ok",
            "documents_indexed": stats["documents_indexed"],
            "chunks_indexed": stats["chunks_indexed"],
        }

    @api.post("/ingest")
    async def ingest(request: Request) -> dict[str, object]:
        """Ingest documents from either a JSON folder_path or multipart file uploads."""
        content_type = request.headers.get("content-type", "").lower()
        docs_to_index: list[tuple[str, str]] = []

        try:
            if "application/json" in content_type:
                try:
                    payload = await request.json()
                except Exception as exc:
                    raise IngestError(400, "Request body must be valid JSON.") from exc

                if not isinstance(payload, dict) or "folder_path" not in payload:
                    raise IngestError(
                        400,
                        "JSON payload must include a 'folder_path' string.",
                    )

                folder_path = payload["folder_path"]
                if not isinstance(folder_path, str):
                    raise IngestError(400, "'folder_path' must be a string.")

                docs_to_index = load_documents_from_folder(
                    folder_path=folder_path,
                    max_file_size_bytes=cfg.max_file_size_bytes,
                )

            elif "multipart/form-data" in content_type:
                form = await request.form()
                uploads = [
                    value
                    for value in form.getlist("files")
                    if isinstance(value, UploadFile)
                ]
                if not uploads:
                    raise IngestError(
                        400,
                        "Multipart upload must include one or more files under field 'files'.",
                    )

                for upload in uploads:
                    file_name = upload.filename or "unnamed.txt"
                    # Read at most max_file_size_bytes + 1 so huge uploads fail fast.
                    raw_bytes = await upload.read(cfg.max_file_size_bytes + 1)
                    text = validate_and_decode_bytes(
                        file_name=file_name,
                        raw_bytes=raw_bytes,
                        max_file_size_bytes=cfg.max_file_size_bytes,
                    )
                    docs_to_index.append((file_name, text))

            else:
                raise IngestError(
                    400,
                    "Use Content-Type 'application/json' with {'folder_path': '...'} "
                    "or 'multipart/form-data' with 'files'.",
                )
        except IngestError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

        added_doc_ids: list[str] = []
        added_chunks = 0
        for file_name, text in docs_to_index:
            doc = index.add_document(file_name=file_name, text=text)
            added_doc_ids.append(doc.id)
            added_chunks += doc.chunk_count

        stats = index.stats()
        return {
            "documents_indexed": len(added_doc_ids),
            "chunks_indexed": added_chunks,
            "total_documents": stats["documents_indexed"],
            "total_chunks": stats["chunks_indexed"],
            "document_ids": added_doc_ids,
        }

    @api.get("/search")
    def search(
        q: str = Query(default="", description="Search query string"),
        k: int = Query(default=5, description="Maximum number of chunks to return"),
    ) -> dict[str, object]:
        if not q.strip():
            raise HTTPException(
                status_code=400,
                detail="Query parameter 'q' must not be empty.",
            )
        if k < 1 or k > cfg.max_top_k:
            raise HTTPException(
                status_code=400,
                detail=f"Query parameter 'k' must be between 1 and {cfg.max_top_k}.",
            )

        results = index.search(query=q, k=k)
        return {
            "query": q,
            "k": k,
            "total_results": len(results),
            "results": [
                {
                    "document_id": item.document_id,
                    "file_name": item.file_name,
                    "chunk_id": item.chunk_id,
                    "snippet": item.snippet,
                    "score": item.score,
                    "start_char": item.start_char,
                    "end_char": item.end_char,
                }
                for item in results
            ],
        }

    @api.get("/documents/{document_id}")
    def get_document(document_id: str) -> dict[str, object]:
        doc = index.get_document(document_id)
        if doc is None:
            raise HTTPException(
                status_code=404,
                detail=f"Document '{document_id}' not found.",
            )
        return {
            "id": doc.id,
            "file_name": doc.file_name,
            "char_count": doc.char_count,
            "chunk_count": doc.chunk_count,
            "created_at": doc.created_at,
            "text": doc.text,
        }

    return api


app = create_app()
