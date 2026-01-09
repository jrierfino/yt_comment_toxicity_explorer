import json
from datetime import datetime
from typing import List

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .config import get_settings
from .database import get_cached_analysis, init_db, save_analysis
from .nlp import (
    band_for_score,
    clean_text,
    cluster_embeddings,
    embed_texts,
    score_toxicity,
    summarize_comments,
)
from .schemas import (
    AnalysisResponse,
    AnalyzeRequest,
    APIError,
    CommentOut,
    HealthResponse,
    Summary,
    TopicSummary,
    VideoMetadata,
)
from .youtube import extract_video_id, fetch_comments, fetch_video_details

app = FastAPI(
    title="YouTube Comment Topic & Toxicity Explorer",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup() -> None:
    init_db()


@app.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse()


@app.post(
    "/analyze",
    response_model=AnalysisResponse,
    responses={400: {"model": APIError}, 404: {"model": APIError}},
)
async def analyze(request: AnalyzeRequest) -> AnalysisResponse:
    settings = get_settings()
    video_id = extract_video_id(str(request.youtube_url))
    if not video_id:
        raise HTTPException(status_code=400, detail="Invalid YouTube URL.")

    if not request.force_refresh:
        cached = get_cached_analysis(video_id, settings.cache_ttl_minutes)
        if cached:
            return AnalysisResponse(**json.loads(cached))

    try:
        video_meta_raw = await fetch_video_details(video_id)
        raw_comments = await fetch_comments(video_id)
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if not raw_comments:
        raise HTTPException(status_code=404, detail="No comments available.")

    texts = [clean_text(c.get("text", "")) for c in raw_comments]
    embeddings = embed_texts(texts)
    toxicity_scores = score_toxicity(texts)
    topic_ids, topic_labels = cluster_embeddings(texts, embeddings)

    enriched_comments: List[CommentOut] = []
    for c, topic_id, tox_score in zip(raw_comments, topic_ids, toxicity_scores):
        enriched_comments.append(
            CommentOut(
                commentId=c.get("commentId", ""),
                text=c.get("text", ""),
                likes=int(c.get("likeCount") or 0),
                topicId=int(topic_id),
                toxicityScore=float(tox_score),
                toxicityBand=band_for_score(float(tox_score)),
                publishTime=c.get("publishTime"),
                parentId=c.get("parentId"),
            )
        )

    topic_dicts, comment_dicts, summary_dict = summarize_comments(
        [c.model_dump() for c in enriched_comments], topic_labels
    )

    response = AnalysisResponse(
        video=VideoMetadata(**video_meta_raw),
        summary=Summary(**summary_dict),
        topics=[
            TopicSummary(**t) for t in sorted(topic_dicts, key=lambda t: t["topicId"])
        ],
        comments=enriched_comments,
        generated_at=datetime.utcnow(),
    )

    save_analysis(video_id, response.model_dump_json())
    return response
