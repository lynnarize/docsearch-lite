# AI Usage Disclosure

## Tools Used
- **Gemini (AI coding assistant):** Used as a pair-programming assistant to scaffold the project structure, draft initial implementations for the tokenizer, chunker, BM25 index, FastAPI endpoints, unit/API tests, Dockerfile, and documentation, and to help me study and review every component for maintainability.

## Examples Where AI Output Was Corrected or Improved
1. **Multipart `UploadFile` bug caught by tests (`src/app.py`):**
   The initial `POST /ingest` handler checked `isinstance(value, UploadFile)` using `fastapi.UploadFile`. When running `pytest`, `test_ingest_via_file_upload` failed with HTTP `400` because `await request.form()` returns `starlette.datastructures.UploadFile` (the parent class). I fixed the import to `from starlette.datastructures import UploadFile` and strengthened `tests/test_api.py` to assert the actual `detail` error message on invalid uploads (binary, unsupported extension, oversized file) so tests cannot pass for the wrong reason.
2. **Keeping the architecture deliberately simple and dependency-light:**
   Rather than introducing extra dependencies (such as third-party BM25 libraries, `pydantic-settings`, or heavy stemming libraries), I kept the core search engine in standard-library Python with clear, small modules so every line is easy to trace, verify, and modify live.

## Parts I Designed, Reviewed, or Verified Myself
- Chose the tech stack (Python + FastAPI), scope (solid Core implementation + GitHub Actions CI), and kept the service strictly offline.
- Reviewed every module line by line (`config.py`, `tokenizer.py`, `chunker.py`, `bm25.py`, `ingest.py`, `app.py`) to ensure I understand and own all code.
- Verified all 17 automated tests locally with `make test` and verified every HTTP endpoint manually with `curl` against a live local server.
- Checked that no secrets or real personal data exist anywhere in the repository or `sample_data/`.
