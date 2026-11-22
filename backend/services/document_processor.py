"""Stage 2: cleaning, structure detection and evidence lookup."""
import re
from collections import Counter
from dataclasses import dataclass, field
from typing import List, Optional, Sequence, Tuple

from config import settings

_HEADING = re.compile(
    r"^(?:(?:section|article|clause|part|schedule)\s+[\dIVXivx]+[.:)]?.{0,90}"
    r"|\d{1,2}(?:\.\d{1,2}){0,2}[.)]?\s+[A-Z][^\n]{2,100}"
    r"|[A-Z][A-Z0-9 ,&/'\-]{5,80})$"
)
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\u200b\ufeff]")


class DocumentError(Exception):
    def __init__(self, code: str, message: str, status: int = 422):
        super().__init__(message)
        self.code, self.message, self.status = code, message, status


def clean_text(raw: str) -> str:
    t = raw.replace("\r\n", "\n").replace("\r", "\n").replace("\u00a0", " ")
    t = _CONTROL.sub("", t)
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r" *\n *", "\n", t)
    t = re.sub(r"\n{3,}", "\n\n", t)
    return t.strip()


def _strip_page_noise(pages: Sequence[str]) -> List[str]:
    """Drop bare page numbers and header/footer lines repeated on most pages."""
    cleaned = [clean_text(p) for p in pages]
    repeated = set()
    if len(cleaned) >= 4:
        counts = Counter(l.strip() for p in cleaned for l in set(p.split("\n")) if 3 < len(l.strip()) < 90)
        repeated = {l for l, c in counts.items() if c >= 0.6 * len(cleaned)}
    out = []
    for p in cleaned:
        lines = [l for l in p.split("\n") if l.strip() not in repeated
                 and not re.fullmatch(r"(?:page\s*)?\d{1,4}(?:\s*(?:of|/)\s*\d{1,4})?", l.strip(), re.I)]
        out.append("\n".join(lines).strip())
    return out


@dataclass
class ProcessedDocument:
    text: str
    name: str = "Pasted text"
    page_starts: List[Tuple[int, int]] = field(default_factory=list)  # (offset, page number)
    headings: List[Tuple[int, str]] = field(default_factory=list)  # (offset, title)

    @property
    def page_count(self) -> Optional[int]:
        return len(self.page_starts) or None

    def page_at(self, pos: int) -> Optional[int]:
        page = None
        for off, num in self.page_starts:
            if off <= pos:
                page = num
            else:
                break
        return page

    def section_at(self, pos: int) -> Optional[str]:
        title = None
        for off, h in self.headings:
            if off <= pos:
                title = h
            else:
                break
        return title

    def locate(self, quote: str) -> Optional[Tuple[int, int, bool]]:
        """Find a quoted excerpt in the document. Returns (start, end, full_match)."""
        pieces = [p.strip(" \"'\u201c\u201d\u2018\u2019.") for p in re.split(r"\.\.\.|\u2026|\[\.\.\.\]", quote)]
        pieces = [p for p in pieces if len(p.split()) >= 3]
        if not pieces:
            return None
        words = max(pieces, key=len).split()
        for n in dict.fromkeys((len(words), min(len(words), 12), min(len(words), 6))):
            pattern = r"\s+".join(re.escape(re.sub(r"['\u2019\u2018]", "'", w)).replace("'", "['\u2019\u2018]") for w in words[:n])
            m = re.search(pattern, self.text, re.I)
            if m:
                return m.start(), m.end(), n == len(words)
        return None


def _headings(text: str) -> List[Tuple[int, str]]:
    found, pos = [], 0
    for line in text.split("\n"):
        s = line.strip()
        if 3 <= len(s) <= 110 and _HEADING.match(s):
            keyword = re.match(r"(?i)(section|article|clause|part|schedule)\b", s)
            if keyword or not s.endswith((".", ",", ";")):
                found.append((pos, s))
        pos += len(line) + 1
    return found


def _validate(text: str) -> None:
    if len(text) < settings.min_doc_chars or len(text.split()) < 30:
        raise DocumentError("too_short", "The document is too short to analyse. Please provide the full text.")
    letters = sum(c.isalpha() for c in text)
    if letters / max(1, len(text)) < 0.5:
        raise DocumentError("not_text", "The content does not look like readable text.")


def from_text(raw: str, name: str = "Pasted text") -> ProcessedDocument:
    if not raw or not raw.strip():
        raise DocumentError("empty_input", "Please paste some text to analyse.", 400)
    if len(raw) > settings.max_text_chars:
        raise DocumentError("text_too_long", f"The text is longer than {settings.max_text_chars:,} characters.", 413)
    text = clean_text(raw)
    _validate(text)
    return ProcessedDocument(text=text, name=name, headings=_headings(text))


def from_pages(pages: Sequence[str], name: str) -> ProcessedDocument:
    parts, starts, offset = [], [], 0
    for i, p in enumerate(_strip_page_noise(pages), start=1):
        if not p:
            continue
        starts.append((offset, i))
        parts.append(p)
        offset += len(p) + 2
    text = "\n\n".join(parts)
    if len(text) > settings.max_text_chars:
        raise DocumentError("text_too_long", f"The document is longer than {settings.max_text_chars:,} characters.", 413)
    _validate(text)
    return ProcessedDocument(text=text, name=name, page_starts=starts, headings=_headings(text))
