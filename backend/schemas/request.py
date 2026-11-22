from typing import Literal, Optional
from pydantic import BaseModel, Field

Mode = Literal["summary", "risks", "data"]
ReviewStatus = Literal["Pending Review", "Verified by Human", "Needs Further Review"]


class TextAnalysisRequest(BaseModel):
    text: str = Field(..., min_length=1)
    mode: Mode
    document_name: Optional[str] = Field(default=None, max_length=200)


class ReviewRequest(BaseModel):
    analysis_id: str = Field(..., min_length=8, max_length=64)
    finding_id: str = Field(..., min_length=8, max_length=64)
    status: ReviewStatus
