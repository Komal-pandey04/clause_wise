"""PDF text extraction (in memory only; nothing is written to disk)."""
from typing import List

import fitz  # PyMuPDF

from config import settings


class PDFError(Exception):
    def __init__(self, code: str, message: str, status: int = 400):
        super().__init__(message)
        self.code, self.message, self.status = code, message, status


def extract_pages(data: bytes) -> List[str]:
    if not data:
        raise PDFError("empty_file", "The uploaded file is empty.")
    if len(data) > settings.max_upload_bytes:
        raise PDFError("file_too_large", f"The file is larger than {settings.max_upload_bytes // (1024 * 1024)} MB.", 413)
    if not data.lstrip()[:5] == b"%PDF-":
        raise PDFError("unsupported_file", "This does not look like a PDF file. Please upload a .pdf document.", 415)
    try:
        doc = fitz.open(stream=data, filetype="pdf")
    except Exception:
        raise PDFError("unreadable_pdf", "The PDF could not be opened. It may be damaged.")
    try:
        if doc.needs_pass:
            raise PDFError("encrypted_pdf", "The PDF is password-protected. Remove the password and try again.")
        if doc.page_count == 0:
            raise PDFError("empty_pdf", "The PDF has no pages.")
        if doc.page_count > settings.max_pdf_pages:
            raise PDFError("too_many_pages", f"The PDF has more than {settings.max_pdf_pages} pages.", 413)
        pages, image_pages = [], 0
        for page in doc:
            try:
                pages.append(page.get_text("text") or "")
            except Exception:
                raise PDFError("extraction_failed", "Text could not be extracted from this PDF.")
            if not pages[-1].strip() and page.get_images():
                image_pages += 1
    finally:
        doc.close()

    total_chars = sum(len(p.strip()) for p in pages)
    if total_chars < 50:
        if image_pages:
            raise PDFError(
                "scanned_pdf",
                "This PDF looks like a scan (pages are images with no text). OCR is needed first: "
                "run it through an OCR tool, or paste the text instead.",
                422,
            )
        raise PDFError("no_text", "No readable text was found in this PDF.", 422)
    return pages
