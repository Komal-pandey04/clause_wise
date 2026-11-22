"""Stage 4: multi-stage LLM analysis with evidence grounding."""
import asyncio
import json
import logging
import re
import uuid
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional, Tuple, Type

from pydantic import BaseModel, ValidationError

from config import settings
from prompts import privacy_prompt, risk_prompt, summary_prompt
from schemas.response import (AnalysisMeta, AnalysisResponse, DataResult, Location, Reviewable, RiskResult, SummaryResult)
from . import verification
from .chunking import make_chunks
from .document_classifier import classify
from .document_processor import ProcessedDocument
from .llm_client import LLMClient, LLMError

log = logging.getLogger("clausewise.analyzer")

MODES: Dict[str, Tuple[Any, Type[BaseModel], str]] = {
    "summary": (summary_prompt, SummaryResult, "summary"),
    "risks": (risk_prompt, RiskResult, "risks"),
    "data": (privacy_prompt, DataResult, "data"),
}
MAX_QUOTE = 1200


def parse_json(raw: str) -> Dict[str, Any]:
    """Extract a JSON object from model output (tolerates fences, prose, trailing commas)."""
    s = raw.strip()
    s = re.sub(r"^```(?:json)?\s*|\s*```$", "", s, flags=re.I)
    start, end = s.find("{"), s.rfind("}")
    if start == -1 or end <= start:
        raise ValueError("no JSON object found")
    s = s[start:end + 1]
    try:
        return json.loads(s)
    except json.JSONDecodeError:
        return json.loads(re.sub(r",\s*([}\]])", r"\1", s))


async def _ask(llm: LLMClient, system: str, user: str, model_cls: Type[BaseModel]) -> BaseModel:
    """Call the LLM and validate against the Pydantic model; one repair retry."""
    prompt, last_err = user, ""
    for attempt in range(2):
        raw = await llm.complete(system, prompt, max_tokens=6000)
        try:
            return model_cls.model_validate(parse_json(raw))
        except (ValueError, ValidationError) as e:
            last_err = type(e).__name__
            prompt = user + "\n\nYour previous reply was not valid JSON for the required schema. Reply again with ONLY the JSON object."
    log.warning("model output invalid after retry (%s)", last_err)
    raise LLMError("llm_invalid_output", "The AI returned a response in an unusable format. Please try again.", 502)


def _key(item: Reviewable) -> str:
    return re.sub(r"\W+", "", item.original_text.lower())[:80]


def _dedupe(items: List[Any]) -> List[Any]:
    seen, out = set(), []
    for it in items:
        k = _key(it)
        if k and k in seen:
            continue
        seen.add(k)
        out.append(it)
    return out


def _merge(mode: str, parts: List[BaseModel]) -> BaseModel:
    first = parts[0]
    if len(parts) == 1:
        return first
    merged = first.model_copy(deep=True)
    targets = [(merged, p) for p in parts[1:]]
    containers = [(merged, [n for n, v in merged if isinstance(v, list)])]
    if mode == "data":
        containers = [(merged.data_analysis, list(merged.data_analysis.model_fields))]
    obj, fields = containers[0]
    for name in fields:
        combined: List[Any] = []
        for p in parts:
            src = p.data_analysis if mode == "data" else p
            combined.extend(getattr(src, name))
        if combined and isinstance(combined[0], Reviewable):
            combined = _dedupe(combined)
        elif combined and isinstance(combined[0], str):
            combined = list(dict.fromkeys(combined))
        setattr(obj, name, combined)
    if mode == "summary":
        merged.missing_or_unclear_information = []
    return merged


def _digest(mode: str, result: BaseModel) -> str:
    if mode == "summary":
        return "\n".join(f"- {k.topic}: {k.explanation}" for k in result.key_points)[:6000]
    if mode == "risks":
        items = result.risky_clauses + result.ambiguous_clauses + result.unusual_restrictions
        return "\n".join(f"- [{c.severity}] {c.clause_title}: {c.plain_language}" for c in items)[:6000]
    d = result.data_analysis
    lines = [f"- collects {c.data_type} ({c.purpose})" for c in d.collected_data]
    lines += [f"- permission {p.permission} ({p.purpose})" for p in d.requested_permissions]
    for name in ("third_party_sharing", "data_retention", "data_deletion_rights", "cross_border_transfer", "unclear_data_practices"):
        lines += [f"- {name}: {x.topic}: {x.description}" for x in getattr(d, name)]
    return "\n".join(lines)[:6000]


async def _reduce_text(llm: LLMClient, mode: str, doc_type: str, result: BaseModel) -> str:
    from prompts.common import RULES
    field = "risk assessment" if mode == "risks" else "overview"
    system = RULES + f'\nTASK: Write a 3-5 sentence plain-language {field} for a {doc_type}, using ONLY the findings listed. Do not add facts. Reply as JSON: {{"text": "..."}}'

    class Out(BaseModel):
        text: str

    digest = _digest(mode, result) or "(no findings)"
    out = await _ask(llm, system, f"Findings from all parts of the document:\n{digest}", Out)
    return out.text.strip()


def _ground(items: List[Reviewable], doc: ProcessedDocument, meta: AnalysisMeta) -> List[Reviewable]:
    """Attach real locations; verify quotes against the document; drop untraceable items."""
    kept = []
    for it in items:
        if not it.original_text.strip():
            meta.dropped_untraceable += 1
            continue
        hit = doc.locate(it.original_text)
        if hit:
            start, end, full = hit
            it.quote_verified = full
            it.evidence_location = Location(section=doc.section_at(start), page=doc.page_at(start))
            if full and end - start <= MAX_QUOTE:
                it.original_text = doc.text[start:end]  # exact wording from the document
        else:
            it.quote_verified = False
        if it.quote_verified is False:
            meta.ungrounded_count += 1
            if hasattr(it, "confidence"):
                it.confidence = "Low"
        it.id = uuid.uuid4().hex
        kept.append(it)
    return kept


def _ground_result(mode: str, result: BaseModel, doc: ProcessedDocument, meta: AnalysisMeta) -> None:
    holders = [(result.data_analysis if mode == "data" else result)]
    for holder in holders:
        for name, value in list(holder):
            if isinstance(value, list) and value and isinstance(value[0], Reviewable):
                setattr(holder, name, _ground(value, doc, meta))


async def analyze(doc: ProcessedDocument, mode: str, llm: Optional[LLMClient] = None) -> AnalysisResponse:
    llm = llm or LLMClient()
    prompt_mod, model_cls, field = MODES[mode]
    meta = AnalysisMeta(page_count=doc.page_count)

    doc_type = await classify(doc.text, llm)
    chunks = make_chunks(doc, settings.chunk_max_chars)
    if len(chunks) > settings.max_chunks:
        raise LLMError("document_too_long", "This document is too long to analyse in one go. Try a shorter excerpt.", 413)
    meta.chunks_analyzed = len(chunks)

    sem = asyncio.Semaphore(3)

    async def run(i: int, chunk: str) -> BaseModel:
        async with sem:
            return await _ask(llm, prompt_mod.SYSTEM, prompt_mod.build_user(chunk, doc_type, i, len(chunks)), model_cls)

    parts = await asyncio.gather(*(run(i, c) for i, c in enumerate(chunks, start=1)))
    result = _merge(mode, list(parts))
    result.document_type = doc_type

    if len(chunks) > 1:
        text = await _reduce_text(llm, mode, doc_type, result)
        if mode == "risks":
            result.risk_assessment = text
        else:
            result.overview = text
        meta.notes.append(
            f"The document was long, so it was analysed in {len(chunks)} parts and the findings were combined. "
            "Check for missing information against the full document."
        )

    _ground_result(mode, result, doc, meta)
    if meta.ungrounded_count:
        meta.notes.append(
            f"{meta.ungrounded_count} finding(s) quote text that could not be found word-for-word in the document. "
            "They are marked and should be checked by a person."
        )
    if meta.dropped_untraceable:
        meta.notes.append(f"{meta.dropped_untraceable} AI finding(s) were removed because they had no supporting quote.")

    analysis_id = uuid.uuid4().hex
    verification.store.register(analysis_id, [r.id for r in result.reviewables()])
    return AnalysisResponse(
        analysis_id=analysis_id, mode=mode, document_name=doc.name,
        analyzed_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        document_type=doc_type, meta=meta, **{field: result},
    )
