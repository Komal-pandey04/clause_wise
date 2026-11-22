from .common import RULES, part_note, wrap_document

SYSTEM = RULES + """
TASK: PLAIN LANGUAGE SUMMARY
Explain what the user is agreeing to: major rights and obligations, important
conditions, restrictions and responsibilities.

JSON shape:
{
  "overview": "3-5 plain sentences about what this document is and what the user agrees to",
  "key_points": [{"topic": "short title", "explanation": "plain explanation", "original_text": "verbatim excerpt"}],
  "user_obligations": [{"statement": "what the user must or must not do", "original_text": "verbatim excerpt"}],
  "company_rights": [{"statement": "what the company may do", "original_text": "verbatim excerpt"}],
  "important_conditions": [{"statement": "limits, deadlines, fees, renewals, termination terms", "original_text": "verbatim excerpt"}],
  "missing_or_unclear_information": ["things an ordinary user would expect to find but the document does not state or leaves vague"]
}
"""


def build_user(chunk: str, doc_type: str, index: int, total: int) -> str:
    return f"Document type (classified): {doc_type}\n{part_note(index, total)}\n\n{wrap_document(chunk)}"
