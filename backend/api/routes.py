import logging

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from config import settings
from schemas.request import Mode, ReviewRequest, TextAnalysisRequest
from schemas.response import AnalysisResponse
from services import ai_analyzer, document_processor, pdf_extractor, verification
from services.document_processor import DocumentError
from services.llm_client import LLMError
from services.pdf_extractor import PDFError

log = logging.getLogger("clausewise.api")
router = APIRouter(prefix="/api")


def _http(code: str, message: str, status: int) -> HTTPException:
    return HTTPException(status_code=status, detail={"code": code, "message": message})


async def _run(doc, mode: str) -> AnalysisResponse:
    try:
        return await ai_analyzer.analyze(doc, mode)
    except LLMError as e:
        raise _http(e.code, e.message, e.status)
    except Exception as e:  # never leak internals to the client
        log.exception("analysis failed: %s", type(e).__name__)
        raise _http("internal_error", "Something went wrong while analysing the document.", 500)


@router.get("/health")
async def health():
    return {"status": "ok", "llm_configured": settings.llm_configured, "provider": settings.llm_provider,
            "max_upload_mb": settings.max_upload_bytes // (1024 * 1024)}


@router.post("/analyze/text", response_model=AnalysisResponse)
async def analyze_text(req: TextAnalysisRequest):
    try:
        doc = document_processor.from_text(req.text, req.document_name or "Pasted text")
    except DocumentError as e:
        raise _http(e.code, e.message, e.status)
    log.info("analyze text mode=%s chars=%d", req.mode, len(doc.text))
    return await _run(doc, req.mode)


@router.post("/analyze/pdf", response_model=AnalysisResponse)
async def analyze_pdf(file: UploadFile = File(...), mode: Mode = Form(...)):
    data = await file.read(settings.max_upload_bytes + 1)  # bounded read, held in memory only
    name = (file.filename or "document.pdf")[:200]
    try:
        pages = pdf_extractor.extract_pages(data)
        doc = document_processor.from_pages(pages, name)
    except (PDFError, DocumentError) as e:
        raise _http(e.code, e.message, e.status)
    finally:
        del data
    log.info("analyze pdf mode=%s pages=%d chars=%d", mode, len(pages), len(doc.text))
    return await _run(doc, mode)


@router.post("/review")
async def review(req: ReviewRequest):
    if not verification.store.set_status(req.analysis_id, req.finding_id, req.status):
        raise _http("review_not_found", "This analysis is no longer on the server (it may have restarted). Run the analysis again to record reviews.", 404)
    return {"finding_id": req.finding_id, "status": req.status}
