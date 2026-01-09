import re
from typing import List, Optional

import httpx

from .config import get_settings
from .schemas import RawComment

YOUTUBE_VIDEO_RE = re.compile(r"(?:v=|\/)([0-9A-Za-z_-]{11})(?:&|$)", re.IGNORECASE)


def extract_video_id(url: str) -> Optional[str]:
    """Extract a YouTube video id from common URL patterns."""
    match = YOUTUBE_VIDEO_RE.search(url)
    return match.group(1) if match else None


async def fetch_video_details(video_id: str) -> dict:
    """Fetch basic video metadata."""
    settings = get_settings()
    if not settings.youtube_api_key:
        raise RuntimeError(
            "YouTube API key missing. Set APP_YOUTUBE_API_KEY to enable ingestion."
        )

    params = {
        "part": "snippet,statistics",
        "id": video_id,
        "key": settings.youtube_api_key,
    }
    async with httpx.AsyncClient(timeout=20.0) as client:
        resp = await client.get(
            "https://www.googleapis.com/youtube/v3/videos", params=params
        )
        if resp.status_code != 200:
            raise RuntimeError(
                f"YouTube API error {resp.status_code}: {resp.text[:200]}"
            )
        data = resp.json()
        items = data.get("items", [])
        if not items:
            raise RuntimeError("Video not found or not accessible.")
        snippet = items[0].get("snippet", {})
        stats = items[0].get("statistics", {})
        return {
            "videoId": video_id,
            "title": snippet.get("title", f"YouTube video {video_id}"),
            "channel": snippet.get("channelTitle"),
            "commentCount": int(stats.get("commentCount", 0)),
        }


async def fetch_comments(video_id: str) -> List[RawComment]:
    """
    Fetch up to N top-level comments (ordered by relevance) plus their replies.

    Returns a list of lightweight dicts. Raises RuntimeError on API problems.
    """
    settings = get_settings()
    if not settings.youtube_api_key:
        raise RuntimeError(
            "YouTube API key missing. Set APP_YOUTUBE_API_KEY to enable ingestion."
        )

    comments: List[RawComment] = []
    top_level_count = 0
    params = {
        "part": "snippet",
        "videoId": video_id,
        "maxResults": 100,
        "textFormat": "plainText",
        "order": "relevance",  # get “top” comments instead of newest
        "key": settings.youtube_api_key,
    }
    page_token: Optional[str] = None

    async with httpx.AsyncClient(timeout=20.0) as client:
        while top_level_count < settings.max_comments:
            if page_token:
                params["pageToken"] = page_token
            resp = await client.get(
                "https://www.googleapis.com/youtube/v3/commentThreads",
                params=params,
            )
            if resp.status_code != 200:
                raise RuntimeError(
                    f"YouTube API error {resp.status_code}: {resp.text[:200]}"
                )
            data = resp.json()
            for item in data.get("items", []):
                top = item["snippet"]["topLevelComment"]
                snippet = top["snippet"]
                comments.append(
                    {
                        "commentId": top.get("id") or item.get("id", ""),
                        "videoId": video_id,
                        "authorName": snippet.get("authorDisplayName"),
                        "text": snippet.get("textDisplay") or "",
                        "likeCount": snippet.get("likeCount") or 0,
                        "publishTime": snippet.get("publishedAt"),
                        "parentId": None,
                    }
                )
                top_level_count += 1

                # Include replies attached to this top-level comment.
                for reply in item.get("replies", {}).get("comments", []):
                    rs = reply["snippet"]
                    comments.append(
                        {
                            "commentId": reply.get("id", ""),
                            "videoId": video_id,
                            "authorName": rs.get("authorDisplayName"),
                            "text": rs.get("textDisplay") or "",
                            "likeCount": rs.get("likeCount") or 0,
                            "publishTime": rs.get("publishedAt"),
                            "parentId": top.get("id") or item.get("id", ""),
                        }
                    )

                if top_level_count >= settings.max_comments:
                    break
            page_token = data.get("nextPageToken")
            if not page_token or top_level_count >= settings.max_comments:
                break

    return comments
