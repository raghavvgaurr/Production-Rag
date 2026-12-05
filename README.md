# Production RAG

An end-to-end Retrieval-Augmented Generation system, built step by step.
This repository currently contains the **ingestion pipeline**: it reads a folder of mixed documents,
splits them into chunks, embeds them with Gemini and stores the vectors in Qdrant Cloud,
with every step traced in Pydantic Logfire.

> Status: ingestion is done and tested. Retrieval, generation and the API come next (see Roadmap).

## How ingestion works

```
DATA/<folder>/*.pdf|docx|pptx|html|txt
        │
        ▼
  Parse ── pypdf (pdfplumber fallback for blank pages) · python-docx · python-pptx · BeautifulSoup · plain text
        │
        ▼
  Chunk ── paragraph-based splitter, max 1500 characters per chunk
        │
        ├──► processed_data/<source_type>/<file>.json   (local copy of the chunks)
        ▼
  Embed ── Gemini gemini-embedding-2-preview (3072-dim), batches of 20,
           waits for Gemini's retryDelay on rate limits;
           falls back to sentence-transformers all-mpnet-base-v2 (768-dim) if Gemini is unreachable
        │
        ▼
  Index ── Qdrant collection "Production_Rag" (cosine), payload: text, source, source_type
           re-ingesting a file replaces its old chunks, so there are no duplicates
```

Each folder is tagged with a `source_type` (`true`, `noisy`, or the folder name), so retrieval
can later be tested on clean documents versus noisy ones.

## Project structure

```
app/
  config.py                     settings loaded from .env
  ingestion/
    processor.py                entry point: scan folders, parse, chunk, embed, index
    loaders/                    pdf.py, office.py, html.py, text.py
    chunking/splitter.py        paragraph chunker
  services/retrieval/
    embedding.py                Gemini embeddings with retry, local fallback
DATA/
  true_data/                    6 clean Kubernetes documents (pptx, docx, html, txt)
  noisy_data/, noisy_data_10/, noisy_data_15/   unrelated technical papers used as noise
```

## Setup

Requires Python 3.14 and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
```

Create a `.env` file in the project root:

```
GOOGLE_API_KEY=your-gemini-key
QDRANT_URL=https://your-cluster.qdrant.io
QDRANT_API_KEY=your-qdrant-key
GROQ_API_KEY=your-groq-key            # used later for generation
GROQ_FALLBACK_API_KEY=second-groq-key
```

Optional, to see traces in Logfire:

```bash
uv run logfire auth
uv run logfire init use --name <your-project>
```

Without a Logfire project the pipeline still runs and logs only to the console.

## Run ingestion

```bash
# ingest one folder and tag it
python -m app.ingestion.processor DATA/true_data true

# add noisy documents to the same collection
python -m app.ingestion.processor DATA/noisy_data_10 noisy

# start clean: delete and recreate the Qdrant collection first
python -m app.ingestion.processor DATA/true_data true --wipe
```

Arguments: `<folder> [source_type] [--wipe]`. If the folder has sub-folders, each one is ingested
with its own `source_type`.

## Results so far

| Folder | Files | Chunks in Qdrant |
|---|---|---|
| `true_data` | 6 (pptx, 2 docx, 2 html, txt) | 79 |
| `noisy_data_10` | 10 (6 pdf, 2 docx, pptx, txt) | in progress |

## Problems solved along the way

- **Ingestion hung forever on Windows.** `unstructured` imports `python-magic`, which picked up
  Git's `msys-magic-1.dll` and froze on load. Office files are now parsed directly with
  `python-docx` and `python-pptx`.
- **Every PDF failed.** `len(PdfReader)` is not supported in current pypdf; it now uses `len(reader.pages)`.
- **HTML files became one huge chunk.** The splitter now breaks oversized blocks by line and by length.
- **Gemini 429 RESOURCE_EXHAUSTED dropped whole files.** Retries now wait for the delay Gemini asks for,
  batches are smaller, and a used-up daily quota gives a clear message.
- **Re-runs created duplicate vectors.** Each file's old chunks are deleted before its new ones are added.
- **Logfire crashed without a project token.** It now sends traces only when a token is present.

## Known limitations

- Scanned (image-only) PDFs give almost no text, because there is no OCR yet.
- The Gemini free tier limits how fast large folders can be embedded.

## Roadmap

- [x] Multi-format ingestion into Qdrant with Logfire tracing
- [ ] Hybrid retrieval (dense + BM25) and reranking
- [ ] Answer generation with Groq (Llama 3.3 70B) and source citations
- [ ] FastAPI service and Streamlit chat UI
- [ ] Evaluation on true vs noisy data (RAGAS)
