"""Pipeline tests with a stub LLM (no network). Run: pytest -q   (from backend/)"""
import json
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import fitz
import pytest

from services import ai_analyzer, document_processor, pdf_extractor
from services.chunking import make_chunks

TERMS = """Terms of Service

1. Account
You must be at least 16 years old to create an account. You are responsible for all activity on your account.

2. Subscription and Billing
Your subscription renews automatically each month unless you cancel at least 48 hours before the renewal date. We may change prices at any time by posting a notice on our website.

3. Your Content
By uploading content you grant us a worldwide, perpetual, irrevocable licence to use, modify and distribute that content for any purpose.

4. Privacy
We collect your precise location, contacts and device identifiers and may share them with advertising partners. We keep data for as long as we consider necessary.

5. Disputes
Any dispute must be resolved through binding arbitration and you waive the right to join a class action.
""" * 2


class StubLLM:
    async def complete(self, system, user, max_tokens=4096):
        if "DOCUMENT CLASSIFICATION" in system:
            return '{"document_type": "Terms and Conditions"}'
        if '{"text"' in system:
            return '{"text": "combined text"}'
        if "RISKY CLAUSES" in system:
            return "```json\n" + json.dumps({
                "risk_assessment": "Some clauses deserve attention.",
                "risky_clauses": [
                    {"clause_title": "Auto-renewal", "original_text": "Your subscription renews automatically each month unless you cancel at least 48 hours before the renewal date.",
                     "plain_language": "x", "why_it_matters": "y", "possible_consequence": "z", "severity": "medium", "confidence": "High"},
                    {"clause_title": "Invented", "original_text": "We may sell your kidneys to the highest bidder at any time.",
                     "plain_language": "x", "why_it_matters": "y", "possible_consequence": "z", "severity": "High", "confidence": "High"},
                    {"clause_title": "No quote", "original_text": "", "plain_language": "x", "why_it_matters": "y", "possible_consequence": "z"},
                ],
            }) + "\n```"
        if "PLAIN LANGUAGE" in system:
            return json.dumps({"overview": "o", "key_points": [{"topic": "Billing", "explanation": "e", "original_text": "Your subscription renews automatically each month"}]})
        return json.dumps({"overview": "o", "data_analysis": {
            "collected_data": [{"data_type": "Location", "original_text": "We collect your precise location, contacts and device identifiers", "concern_level": "high", "retention": None}],
            "data_retention": [{"topic": "Retention", "description": "Vague", "original_text": "as long as we consider necessary"}]}})


@pytest.mark.asyncio
async def test_risks_grounding():
    doc = document_processor.from_text(TERMS)
    res = await ai_analyzer.analyze(doc, "risks", StubLLM())
    clauses = res.risks.risky_clauses
    assert [c.clause_title for c in clauses] == ["Auto-renewal", "Invented"]  # empty-quote item dropped
    assert clauses[0].quote_verified and clauses[0].evidence_location.section
    assert clauses[0].severity == "Medium"
    assert clauses[1].quote_verified is False and clauses[1].confidence == "Low"
    assert res.meta.dropped_untraceable == 1 and res.meta.ungrounded_count == 1


@pytest.mark.asyncio
async def test_summary_and_data():
    doc = document_processor.from_text(TERMS)
    s = await ai_analyzer.analyze(doc, "summary", StubLLM())
    assert s.summary.key_points[0].quote_verified
    d = await ai_analyzer.analyze(doc, "data", StubLLM())
    item = d.data.data_analysis.collected_data[0]
    assert item.concern_level == "High" and item.retention == "Not specified in the document" and item.quote_verified


def make_pdf(pages):
    pdf = fitz.open()
    for t in pages:
        p = pdf.new_page()
        p.insert_textbox(fitz.Rect(40, 40, 555, 800), t, fontsize=10)
    return pdf.tobytes()


@pytest.mark.asyncio
async def test_pdf_pages():
    data = make_pdf([TERMS[:700], TERMS[700:1400], TERMS[1400:]])
    doc = document_processor.from_pages(pdf_extractor.extract_pages(data), "t.pdf")
    res = await ai_analyzer.analyze(doc, "risks", StubLLM())
    assert res.risks.risky_clauses[0].evidence_location.page in (1, 2, 3)
    assert res.meta.page_count == 3


def test_pdf_errors():
    with pytest.raises(pdf_extractor.PDFError) as e:
        pdf_extractor.extract_pages(b"hello")
    assert e.value.code == "unsupported_file"
    blank = fitz.open(); blank.new_page()
    with pytest.raises(pdf_extractor.PDFError) as e:
        pdf_extractor.extract_pages(blank.tobytes())
    assert e.value.code in ("no_text", "scanned_pdf")


def test_chunking_keeps_clauses():
    doc = document_processor.from_text(TERMS * 6)
    chunks = make_chunks(doc, 1500)
    assert len(chunks) > 1 and all(len(c) <= 1700 for c in chunks)
    assert "".join(chunks).replace("\n", "") == doc.text.replace("\n", "")


def test_short_input_rejected():
    with pytest.raises(document_processor.DocumentError):
        document_processor.from_text("too short")


def test_parse_json_recovery():
    assert ai_analyzer.parse_json('Here: {"a": [1,2,],}')["a"] == [1, 2]
