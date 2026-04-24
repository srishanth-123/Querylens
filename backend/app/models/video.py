from pydantic import BaseModel
from typing import List, Optional


class VideoMetadata(BaseModel):
    video_id: str
    filename: str
    status: str
    message: str


class SummaryResponse(BaseModel):
    video_id: str
    summary: str


class QARequest(BaseModel):
    question: str


class QAResponse(BaseModel):
    video_id: str
    question: str
    answer: str
    context_snippets: Optional[List[str]] = None
