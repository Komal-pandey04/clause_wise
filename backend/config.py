import os
from dotenv import load_dotenv

load_dotenv()


def _int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, default))
    except ValueError:
        return default


class Settings:
    llm_provider = os.getenv("LLM_PROVIDER", "gemini").strip().lower()
    llm_api_key = (os.getenv("GEMINI_API_KEY") or os.getenv("LLM_API_KEY") or "").strip()
    llm_model = os.getenv("LLM_MODEL", "gemini-3.5-flash-lite").strip()
    llm_base_url = os.getenv("LLM_BASE_URL", "").strip().rstrip("/")
    llm_timeout = _int("LLM_TIMEOUT_SECONDS", 120)

    max_upload_bytes = _int("MAX_UPLOAD_MB", 10) * 1024 * 1024
    max_pdf_pages = _int("MAX_PDF_PAGES", 200)
    max_text_chars = _int("MAX_TEXT_CHARS", 400_000)
    chunk_max_chars = _int("CHUNK_MAX_CHARS", 12_000)
    max_chunks = _int("MAX_CHUNKS", 12)
    min_doc_chars = 200

    cors_origins = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",") if o.strip()]

    @property
    def llm_configured(self) -> bool:
        return bool(self.llm_api_key)


settings = Settings()
