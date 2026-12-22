# DocSearch Lite

A small, fully offline HTTP service that ingests text documents (`.txt`, `.md`), splits them into overlapping chunks, and searches them using **Okapi BM25** across both **English** and **Bahasa Indonesia**.

No external APIs, hosted models, or internet services are called at runtime.

---

## Quick Start

### Option 1: Local Python (one command to install, run, and test)

```bash
# 1. Create a virtual environment and install dependencies (build-time only)
make install

# 2. Start the server on http://localhost:8000
make run

# 3. Run all unit and end-to-end API tests
make test
```

### Option 2: Docker Compose

```bash
docker compose up --build
```

### Configuration

All tunable settings are read from environment variables (see `.env.example`):

| Variable | Default | Description |
| --- | --- | --- |
| `HOST` | `0.0.0.0` | Server bind address |
| `PORT` | `8000` | Server port |
| `CHUNK_SIZE` | `400` | Target chunk size in characters |
| `CHUNK_OVERLAP` | `80` | Overlap between consecutive chunks in characters |
| `MAX_FILE_SIZE_BYTES` | `1048576` | Max allowed file size (1 MB) |
| `MAX_TOP_K` | `50` | Maximum value allowed for `k` in `/search` |
| `REMOVE_STOPWORDS` | `true` | Remove common English & Indonesian stopwords |

---

## API Reference

| Endpoint | Description |
| --- | --- |
| `GET /health` | Returns service status (`ok`), number of documents indexed, and number of chunks indexed. |
| `POST /ingest` | Ingests `.txt` / `.md` files from a JSON `{"folder_path": "sample_data"}` payload **or** multipart file uploads (`-F "files=@..."`). Returns indexed counts and document IDs. |
| `GET /search?q=...&k=5` | Returns the top-`k` chunks ranked by BM25 with `document_id`, `file_name`, `chunk_id`, `snippet`, `score`, `start_char`, and `end_char`. |
| `GET /documents/{id}` | Returns a document's metadata (`id`, `file_name`, `char_count`, `chunk_count`, `created_at`) and full `text`. |

See [EVIDENCE.md](EVIDENCE.md) for verified `pytest` output and example `curl` requests/responses.

---

## Project Structure

```text
src/
├── config.py      # Environment variable loading and validation
├── models.py      # Dataclasses for Document, Chunk, SearchResult
├── tokenizer.py   # Bilingual (EN + ID) normalization and stopword filtering
├── chunker.py     # Sliding-window chunker with natural boundaries & exact offsets
├── bm25.py        # In-memory Okapi BM25 index (standard library only)
├── ingest.py      # File validation (extension, size, binary/UTF-8 checks)
└── app.py         # FastAPI endpoints and HTTP error handling
sample_data/       # 6 synthetic documents (3 English, 3 Bahasa Indonesia)
tests/             # Unit tests (tokenizer, chunker, BM25) + API tests
.github/workflows/ # CI workflow running pytest on push and pull request
```

---

## Design Decisions & Trade-offs

### 1. Ranking: Self-Contained Okapi BM25 (`src/bm25.py`)
I implemented **Okapi BM25** directly using Python's standard library (`math`, `collections.Counter`) instead of adding an external search dependency.

How it works for each unique query term $t$ in chunk $d$:

- **IDF (Inverse Document Frequency):** Rewards rare terms across the corpus and down-weights very common terms.
  $$\text{IDF}(t) = \ln\left(\frac{N - df + 0.5}{df + 0.5} + 1\right)$$
  Adding `+ 1` (the Lucene BM25 variant) ensures IDF stays strictly positive even on small corpora where a word appears in more than half of the chunks.
- **TF Saturation & Length Normalization:** Rewards chunks where a term appears multiple times, with diminishing returns (`k1 = 1.5`), and normalizes by chunk token length relative to the average chunk length (`b = 0.75`).
  $$\text{score}(t, d) = \text{IDF}(t) \cdot \frac{tf \cdot (k_1 + 1)}{tf + k_1 \cdot \left(1 - b + b \cdot \frac{|d|}{\text{avgdl}}\right)}$$

**Trade-off:** Implementing BM25 in ~40 lines makes every calculation transparent, testable, and easy to modify during debugging, with zero external dependency risk. The trade-off is that searching scans all indexed chunks in Python ($O(\text{chunks} \times \text{query terms})$) rather than using a disk-backed inverted index.

### 2. Bilingual Text Handling (`src/tokenizer.py`)
Both English and Bahasa Indonesia use Latin script, so text goes through:
1. Unicode `NFKC` normalization and `.lower()` case folding.
2. Regex tokenization (`[a-z0-9]+`), which removes punctuation and naturally splits hyphenated Indonesian reduplications (e.g., `hari-hari` $\rightarrow$ `["hari", "hari"]`).
3. **Deliberate stopword choice:** A small, curated bilingual stopword set (`ENGLISH_STOPWORDS | INDONESIAN_STOPWORDS`) is filtered by default (`REMOVE_STOPWORDS=true`) to reduce noise from words like `the`, `is`, `yang`, `dan`, `di`. If removing stopwords leaves zero tokens (e.g., a query like `"to be"`), the tokenizer falls back to the unfiltered tokens so the query still runs.

**Trade-off:** I intentionally skipped heavy language-specific stemmers (such as Sastrawi for Indonesian or Snowball for English) to keep the service lightweight, fast, and free of language-detection errors on mixed-language documents.

### 3. Chunking Strategy (`src/chunker.py`)
- **Size:** `400` characters (`CHUNK_SIZE`). Short enough to return focused, readable snippets while keeping full paragraphs/rules intact.
- **Overlap:** `80` characters (`CHUNK_OVERLAP`, 20%). Prevents losing context when relevant keywords span across two adjacent chunks.
- **Natural boundaries & exact offsets:** When splitting, the chunker looks slightly backward (within the last 40% of the window) for paragraph breaks (`\n\n`), newlines (`\n`), sentence endings (`. `, `! `, `? `), or spaces (` `) so words are not cut in half. Every chunk stores exact `(start_char, end_char)` offsets so `document.text[start_char:end_char] == chunk.snippet` always holds.

### 4. Storage & Scope
- **Storage:** In-memory Python dictionaries and lists inside `BM25Index`. This keeps the Core implementation clean, deterministic, and easy to reason about within the time-box.
- **Stretch goal:** Added a lightweight GitHub Actions CI workflow (`.github/workflows/ci.yml`) that runs `pytest -v` on every push and pull request.

---

## Assumptions

- Input documents are UTF-8 plain text (`.txt`) or Markdown (`.md`) files.
- When ingesting a folder via `POST /ingest`, only top-level `.txt` and `.md` files in that folder are read (sorted alphabetically for deterministic document IDs).
- Calling `POST /ingest` appends new documents to the current in-memory index.
- All sample documents in `sample_data/` are synthetic company guidelines written for this task and contain no real personal data.

---

## Known Limitations

- **No persistence across restarts:** Because the index is stored in memory, restarting the process clears indexed documents.
- **Linear search scan:** Scoring iterates through all chunks in memory; fast for hundreds or a few thousand chunks, but not designed for millions of chunks without an inverted index.
- **No morphological stemming:** Exact inflected forms must match (e.g., `mengajukan` will not match `pengajuan`, and `running` will not match `run`).
- **Single-process concurrency:** Concurrent `/ingest` and `/search` calls share in-memory state without locking.
- **Path trust for `folder_path`:** `POST /ingest` accepts any readable local directory path on the host; in a multi-tenant deployment this should be restricted to an allowlisted root directory.

---

## What I Would Do Next With More Time

1. **Persistent storage (SQLite + FTS5 or persisted tables):** Save documents and chunks to SQLite so the index survives restarts, and restrict folder ingestion to a configured safe root directory.
2. **Inverted index & thread safety:** Maintain a `term -> list[chunk_idx]` postings map so search only scores matching chunks instead of scanning every chunk, guarded by a read/write lock.
3. **Incremental indexing & deduplication:** Track file path + SHA-256 content hash to skip unchanged files, re-index modified files, and remove deleted files.
4. **Evaluation benchmark:** Add a labelled bilingual query set (15+ queries) to measure `Precision@k` and `MRR`, then benchmark whether Indonesian/English stemming improves retrieval quality.
