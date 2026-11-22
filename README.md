# Clausewise: Terms & Conditions in plain language

Paste or upload a Terms of Service, Privacy Policy or contract. Clausewise explains it in everyday language, flags risky clauses, and lists the data and permissions requested. Every finding quotes the document and has a human-review control. It is not legal advice.

## Stack
- **Frontend:** React 18, Vite, Tailwind CSS, Lucide React, Axios, React Router
- **Backend:** Python 3.10+, FastAPI, Pydantic v2, PyMuPDF, httpx, python-dotenv
- **AI:** any LLM via env vars. Claude (Anthropic Messages API) by default; any OpenAI-compatible endpoint also works.

## Folder structure
```
backend/
  main.py  config.py  requirements.txt  .env.example
  api/routes.py                 # /api/health, /analyze/text, /analyze/pdf, /review
  services/
    pdf_extractor.py            # Stage 1: PDF -> text per page (in memory)
    document_processor.py       # Stage 2: cleaning, headings, page/section lookup, quote locator
    chunking.py                 # Stage 2: clause-aware chunks for long documents
    document_classifier.py      # Stage 3: document type
    ai_analyzer.py              # Stage 4: per-chunk LLM analysis, merge, evidence grounding
    llm_client.py               # provider abstraction (anthropic | openai-compatible)
    verification.py             # human-review state (in memory, no document text)
  schemas/  request.py response.py   # Pydantic models
  prompts/  common.py summary_prompt.py risk_prompt.py privacy_prompt.py
  tests/test_pipeline.py        # stub-LLM tests (no network)
frontend/src/  components/  pages/  hooks/  services/
```

## How the pipeline keeps findings honest
1. The model must return JSON with a **verbatim quote** for every finding; output is validated with Pydantic (one repair retry).
2. The backend **searches for each quote in the document**. Matches are replaced with the document's exact wording and given the real page and section. Quotes that can't be found are kept but marked, with confidence forced to Low. Findings with no quote are dropped.
3. Document text is wrapped as untrusted data; the prompts tell the model to ignore instructions inside it.
4. Long documents are split on clause boundaries, analysed in parts (3 at a time) and merged, then one extra call writes the overall summary from the merged findings.

## Setup
Requires Python 3.10+ and Node 18+.

### Backend
```bash
cd backend
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                   # then edit .env
uvicorn main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev        # http://localhost:5173 (proxies /api to http://127.0.0.1:8000)
```

### Configure the LLM (`backend/.env`)
| Variable | Meaning |
|---|---|
| `LLM_PROVIDER` | `anthropic` (default) or `openai` (any OpenAI-compatible `/chat/completions`) |
| `LLM_API_KEY` | your key. Never commit `.env`. |
| `LLM_MODEL` | e.g. `claude-sonnet-5-5` |
| `LLM_BASE_URL` | optional override (e.g. `http://localhost:11434/v1` for Ollama) |
| `LLM_TIMEOUT_SECONDS`, `MAX_UPLOAD_MB`, `MAX_PDF_PAGES`, `CHUNK_MAX_CHARS`, `MAX_CHUNKS`, `CORS_ORIGINS` | limits and CORS |

Without a key the API returns a clear `llm_not_configured` error and the UI shows setup instructions. No fake results are ever produced.

### Tests
```bash
cd backend && pytest -q
```

## Known limitations
- **Scanned PDFs** (images) are rejected with a message; OCR isn't built in.
- Review states live in server memory (last 200 analyses) and the browser session. They are lost on restart or refresh. Results are not stored permanently by design.
- The quote check confirms the wording exists, **not** that the AI's interpretation is right. That's what human review is for.
- Very long documents (> `MAX_CHUNKS` parts) are refused; "missing information" can't be judged reliably when a document is analysed in parts.
- Single-user, no authentication or rate limiting. Add both before exposing publicly.
- Not tested against a live LLM in the build environment (no API key available there); the pipeline is tested with a stub model, so run one real analysis after adding your key.
