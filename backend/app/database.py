from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy import Column, DateTime, String, Text, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

from .config import get_settings


class Base(DeclarativeBase):
    pass


class AnalysisRecord(Base):
    __tablename__ = "analyses"

    video_id: Mapped[str] = mapped_column(String, primary_key=True)
    payload: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


def _make_engine():
    settings = get_settings()
    connect_args = {}
    if settings.database_url.startswith("sqlite"):
        connect_args["check_same_thread"] = False
    return create_engine(settings.database_url, connect_args=connect_args)


engine = _make_engine()
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


def init_db() -> None:
    """Create tables if missing."""
    Base.metadata.create_all(bind=engine)


def get_cached_analysis(video_id: str, freshness_minutes: int) -> Optional[str]:
    """Return cached analysis payload if it exists and is fresh enough."""
    now = datetime.utcnow()
    stale_before = now - timedelta(minutes=freshness_minutes)
    with SessionLocal() as session:
        stmt = select(AnalysisRecord).where(AnalysisRecord.video_id == video_id)
        record = session.scalars(stmt).first()
        if record and record.created_at >= stale_before:
            return record.payload
    return None


def save_analysis(video_id: str, payload: str) -> None:
    """Persist analysis JSON payload, replacing any previous entry."""
    with SessionLocal() as session:
        existing = session.get(AnalysisRecord, video_id)
        if existing:
            existing.payload = payload
            existing.created_at = datetime.utcnow()
        else:
            record = AnalysisRecord(video_id=video_id, payload=payload)
            session.add(record)
        session.commit()
