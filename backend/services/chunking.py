"""Split long documents on clause/heading boundaries without cutting clauses."""
import re
from typing import List

from .document_processor import ProcessedDocument


def _split_big(segment: str, limit: int) -> List[str]:
    out, cur = [], ""
    for para in segment.split("\n\n"):
        pieces = [para]
        if len(para) > limit:  # very long paragraph: split on sentence ends, then hard-cut
            pieces = re.split(r"(?<=[.;:!?])\s+", para)
            pieces = [p[i:i + limit] for p in pieces for i in range(0, max(len(p), 1), limit)]
        for piece in pieces:
            if cur and len(cur) + len(piece) + 2 > limit:
                out.append(cur)
                cur = ""
            cur += (("\n\n" if cur else "") + piece)
    if cur:
        out.append(cur)
    return out


def make_chunks(doc: ProcessedDocument, max_chars: int) -> List[str]:
    if len(doc.text) <= max_chars:
        return [doc.text]
    bounds = [0] + [o for o, _ in doc.headings if o > 0] + [len(doc.text)]
    segments: List[str] = []
    for a, b in zip(bounds, bounds[1:]):
        seg = doc.text[a:b]
        segments.extend([seg] if len(seg) <= max_chars else _split_big(seg, max_chars))
    chunks, cur = [], ""
    for seg in segments:
        if cur and len(cur) + len(seg) > max_chars:
            chunks.append(cur)
            cur = ""
        cur += seg
    if cur:
        chunks.append(cur)
    return [c for c in chunks if c.strip()]
