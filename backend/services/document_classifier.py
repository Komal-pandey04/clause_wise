"""Stage 3: classify the document so later prompts can be tailored."""
import logging
from typing import Optional

from prompts.common import RULES, wrap_document
from .llm_client import LLMClient, LLMError

log = logging.getLogger("clausewise.classifier")

DOC_TYPES = [
    "Terms and Conditions", "Privacy Policy", "Employment Contract",
    "Service Agreement", "Subscription Agreement", "Other legal document",
]

SYSTEM = RULES + f"""
TASK: DOCUMENT CLASSIFICATION
Choose exactly one label from: {DOC_TYPES}.
Reply with JSON: {{"document_type": "<label>"}}
"""


async def classify(text: str, llm: LLMClient) -> str:
    from .ai_analyzer import parse_json  # local import avoids a cycle
    sample = text[:4000]
    try:
        raw = await llm.complete(SYSTEM, wrap_document(sample), max_tokens=100)
        label = str(parse_json(raw).get("document_type", "")).strip()
    except LLMError as e:
        if e.code in (
            "llm_not_configured", "llm_auth", "llm_bad_config", "llm_model_not_found",
            "llm_rate_limited", "llm_timeout", "llm_unreachable", "llm_unavailable",
        ):
            raise
        return "Other legal document"
    except Exception:
        return "Other legal document"
    for t in DOC_TYPES:
        if label.lower() == t.lower():
            return t
    return "Other legal document"
