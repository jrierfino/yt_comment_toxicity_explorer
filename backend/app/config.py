import os
from functools import lru_cache

from dotenv import load_dotenv
from pydantic import BaseModel, Field

# Load environment variables from a local .env file if present.
load_dotenv()


class Settings(BaseModel):
    """Application configuration."""

    youtube_api_key: str | None = Field(
        default=None, description="YouTube Data API key used for comment ingestion."
    )
    max_comments: int = Field(
        default=5000, description="Maximum number of top-level comments to fetch."
    )
    cache_ttl_minutes: int = Field(
        default=60 * 24,
        description="Minutes before cached analysis is considered stale.",
    )
    database_url: str = Field(
        default="sqlite:///./data/app.db",
        description="SQLAlchemy database URL. SQLite by default for easy local setup.",
    )
    embedding_model: str = Field(
        default="sentence-transformers/all-MiniLM-L6-v2",
        description="SentenceTransformer model to embed comments.",
    )
    toxicity_model: str = Field(
        default="unitary/unbiased-toxic-roberta",
        description="HuggingFace model id for toxicity classification.",
    )
    max_topics: int = Field(
        default=8, description="Upper bound for number of discovered topics."
    )
    min_topics: int = Field(
        default=3, description="Lower bound for number of discovered topics."
    )
    topic_keywords: int = Field(
        default=4, description="Number of keywords to use in topic labels."
    )

    class Config:
        env_prefix = "APP_"
        case_sensitive = False


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Cached settings instance populated from environment variables."""
    env = os.environ
    return Settings(
        youtube_api_key=env.get("APP_YOUTUBE_API_KEY"),
        max_comments=int(
            env.get(
                "APP_MAX_COMMENTS",
                Settings.model_fields["max_comments"].default,
            )
        ),
        cache_ttl_minutes=int(
            env.get(
                "APP_CACHE_TTL_MINUTES",
                Settings.model_fields["cache_ttl_minutes"].default,
            )
        ),
        database_url=env.get(
            "APP_DATABASE_URL", Settings.model_fields["database_url"].default
        ),
        embedding_model=env.get(
            "APP_EMBEDDING_MODEL", Settings.model_fields["embedding_model"].default
        ),
        toxicity_model=env.get(
            "APP_TOXICITY_MODEL", Settings.model_fields["toxicity_model"].default
        ),
        max_topics=int(
            env.get("APP_MAX_TOPICS", Settings.model_fields["max_topics"].default)
        ),
        min_topics=int(
            env.get("APP_MIN_TOPICS", Settings.model_fields["min_topics"].default)
        ),
        topic_keywords=int(
            env.get(
                "APP_TOPIC_KEYWORDS",
                Settings.model_fields["topic_keywords"].default,
            )
        ),
    )
