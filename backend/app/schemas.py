from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, HttpUrl


class AnalyzeRequest(BaseModel):
    youtube_url: HttpUrl = Field(..., description="YouTube video URL to analyze.")
    force_refresh: bool = Field(
        default=False, description="Force re-computation even if cached."
    )


class VideoMetadata(BaseModel):
    videoId: str
    title: str
    channel: Optional[str] = None
    commentCount: Optional[int] = None


class BandDistribution(BaseModel):
    safe: float
    borderline: float
    toxic: float


class Summary(BaseModel):
    videoToxicityScore: float
    videoToxicityLabel: str
    bandDistribution: BandDistribution


class TopicSummary(BaseModel):
    topicId: int
    label: str
    numComments: int
    avgToxicity: float


class CommentOut(BaseModel):
    commentId: str
    text: str
    likes: int
    topicId: int
    toxicityScore: float
    toxicityBand: str
    publishTime: Optional[str] = None
    parentId: Optional[str] = None


class AnalysisResponse(BaseModel):
    video: VideoMetadata
    summary: Summary
    topics: List[TopicSummary]
    comments: List[CommentOut]
    generated_at: datetime


class HealthResponse(BaseModel):
    status: str = "ok"
    message: str = "Service is healthy."
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class APIError(BaseModel):
    detail: str


RawComment = Dict[str, Any]
