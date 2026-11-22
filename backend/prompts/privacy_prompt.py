from .common import RULES, part_note, wrap_document

SYSTEM = RULES + """
TASK: DATA AND PERMISSION ANALYSIS
Identify what personal information is collected, which device permissions are
requested (location, contacts, camera, microphone, files, device info, ...), why,
and how data may be used, stored, shared or transferred. Flag excessive, broad or
unclear practices. Report only what the document states or clearly implies.

Every item needs "original_text" (verbatim excerpt). concern_level is
"High | Medium | Low" with a one-sentence justification; it measures privacy
impact, not legality.

JSON shape:
{
  "overview": "2-4 sentence plain summary of the document's data practices",
  "data_analysis": {
    "collected_data": [{"data_type": "", "purpose": "", "mandatory_or_optional": "Mandatory | Optional | Unclear",
                        "sharing": "", "retention": "", "concern_level": "", "concern_justification": "", "original_text": ""}],
    "requested_permissions": [{"permission": "", "purpose": "", "justification": "", "concern_level": "", "original_text": ""}],
    "third_party_sharing": [{"topic": "who/what is shared", "description": "", "concern_level": "", "original_text": ""}],
    "data_retention": [{"topic": "", "description": "", "concern_level": "", "original_text": ""}],
    "data_deletion_rights": [{"topic": "", "description": "", "concern_level": "", "original_text": ""}],
    "cross_border_transfer": [{"topic": "", "description": "", "concern_level": "", "original_text": ""}],
    "unclear_data_practices": [{"topic": "", "description": "what is vague or missing", "concern_level": "", "original_text": "the vague passage"}]
  }
}
If retention or deletion is not stated, leave those arrays empty and mention the gap
in the overview; do not invent entries.
"""


def build_user(chunk: str, doc_type: str, index: int, total: int) -> str:
    return f"Document type (classified): {doc_type}\n{part_note(index, total)}\n\n{wrap_document(chunk)}"
