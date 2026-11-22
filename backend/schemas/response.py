from __future__ import annotations

from typing import Annotated, Any, Iterator, List, Literal, Optional

from pydantic import BaseModel, BeforeValidator, Field

NS = "Not specified in the document"
Level = Literal["High", "Medium", "Low"]
ReviewStatus = Literal["Pending Review", "Verified by Human", "Needs Further Review"]


def _level(v: Any) -> Any:
    if isinstance(v, str):
        return {"high": "High", "medium": "Medium", "med": "Medium", "moderate": "Medium", "low": "Low"}.get(v.strip().lower(), v)
    return v


def _str(v: Any) -> str:
    return NS if v is None or str(v).strip() == "" else str(v).strip()


def _opt_str(v: Any) -> str:
    return "" if v is None else str(v).strip()


def _list(v: Any) -> Any:
    if v is None:
        return []
    if isinstance(v, str):
        return [v]
    return v


Lvl = Annotated[Level, BeforeValidator(_level)]
Str = Annotated[str, BeforeValidator(_str)]
OptStr = Annotated[str, BeforeValidator(_opt_str)]
StrList = Annotated[List[str], BeforeValidator(_list)]


class Location(BaseModel):
    section: Optional[str] = None
    page: Optional[int] = None


class Reviewable(BaseModel):
    """Anything a human can verify: it must carry evidence from the document."""
    id: str = ""
    original_text: OptStr = ""
    evidence_location: Location = Field(default_factory=Location)
    quote_verified: Optional[bool] = None  # set by the backend, never by the LLM
    review_status: ReviewStatus = "Pending Review"


# ---- Summary mode ---------------------------------------------------------
class KeyPoint(Reviewable):
    topic: Str
    explanation: Str


class Statement(Reviewable):
    statement: Str


class SummaryResult(BaseModel):
    document_type: str = ""
    overview: Str = NS
    key_points: List[KeyPoint] = []
    user_obligations: List[Statement] = []
    company_rights: List[Statement] = []
    important_conditions: List[Statement] = []
    missing_or_unclear_information: StrList = []

    def reviewables(self) -> Iterator[Reviewable]:
        yield from self.key_points
        yield from self.user_obligations
        yield from self.company_rights
        yield from self.important_conditions


# ---- Risky clauses mode ---------------------------------------------------
class ClauseFinding(Reviewable):
    clause_title: Str
    plain_language: Str
    why_it_matters: Str
    possible_consequence: Str
    severity: Lvl = "Low"
    severity_justification: Str = NS
    confidence: Lvl = "Medium"


class RiskResult(BaseModel):
    document_type: str = ""
    risk_assessment: Str = NS
    risky_clauses: List[ClauseFinding] = []
    ambiguous_clauses: List[ClauseFinding] = []
    unusual_restrictions: List[ClauseFinding] = []
    recommended_questions: StrList = []

    def reviewables(self) -> Iterator[Reviewable]:
        yield from self.risky_clauses
        yield from self.ambiguous_clauses
        yield from self.unusual_restrictions


# ---- Data & permissions mode ---------------------------------------------
class CollectedData(Reviewable):
    data_type: Str
    purpose: Str = NS
    mandatory_or_optional: Str = "Unclear"
    sharing: Str = NS
    retention: Str = NS
    concern_level: Lvl = "Low"
    concern_justification: Str = NS


class Permission(Reviewable):
    permission: Str
    purpose: Str = NS
    justification: Str = NS
    concern_level: Lvl = "Low"


class DataPractice(Reviewable):
    topic: Str
    description: Str
    concern_level: Lvl = "Low"


class DataAnalysis(BaseModel):
    collected_data: List[CollectedData] = []
    requested_permissions: List[Permission] = []
    third_party_sharing: List[DataPractice] = []
    data_retention: List[DataPractice] = []
    data_deletion_rights: List[DataPractice] = []
    cross_border_transfer: List[DataPractice] = []
    unclear_data_practices: List[DataPractice] = []


class DataResult(BaseModel):
    document_type: str = ""
    overview: Str = NS
    data_analysis: DataAnalysis = Field(default_factory=DataAnalysis)

    def reviewables(self) -> Iterator[Reviewable]:
        for name in DataAnalysis.model_fields:
            yield from getattr(self.data_analysis, name)


# ---- Envelope -------------------------------------------------------------
class AnalysisMeta(BaseModel):
    page_count: Optional[int] = None
    chunks_analyzed: int = 1
    ungrounded_count: int = 0
    dropped_untraceable: int = 0
    notes: List[str] = []


class AnalysisResponse(BaseModel):
    analysis_id: str
    mode: Literal["summary", "risks", "data"]
    document_name: str
    analyzed_at: str
    document_type: str
    meta: AnalysisMeta
    summary: Optional[SummaryResult] = None
    risks: Optional[RiskResult] = None
    data: Optional[DataResult] = None
