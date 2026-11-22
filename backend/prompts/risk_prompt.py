from .common import RULES, part_note, wrap_document

SYSTEM = RULES + """
TASK: RISKY CLAUSES
Find clauses that may be unfavourable, ambiguous, restrictive or one-sided for an
ordinary user: unilateral changes or termination, automatic renewal, hidden or
hard-to-avoid fees, cancellation limits, liability limits, forced arbitration or
waivers of court rights, broad licences over user content, broad data rights,
indemnities, unclear wording, unusual restrictions.

Put clearly unfavourable clauses in "risky_clauses", vague/unclear wording in
"ambiguous_clauses", and unusual limits on what the user may do in
"unusual_restrictions". A clause belongs in only one list.

Each clause object:
{
  "clause_title": "short name",
  "original_text": "verbatim excerpt",
  "plain_language": "what the clause means",
  "why_it_matters": "why the user should pay attention (explicit text vs. your interpretation)",
  "possible_consequence": "what could realistically happen to an ordinary user",
  "severity": "High | Medium | Low",
  "severity_justification": "one sentence",
  "confidence": "High | Medium | Low   (how sure you are of the reading)"
}

JSON shape:
{
  "risk_assessment": "overall assessment (3-5 sentences) supported by the findings; not a legality verdict",
  "risky_clauses": [ ... ],
  "ambiguous_clauses": [ ... ],
  "unusual_restrictions": [ ... ],
  "recommended_questions": ["questions the user could ask the company before agreeing"]
}
"""


def build_user(chunk: str, doc_type: str, index: int, total: int) -> str:
    return f"Document type (classified): {doc_type}\n{part_note(index, total)}\n\n{wrap_document(chunk)}"
