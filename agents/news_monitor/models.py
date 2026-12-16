"""Normalized article metadata used by the news monitoring pipeline."""

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class NewsArticle:
    """Metadata and a source link; article body text is deliberately omitted."""

    title: str
    url: str
    source: str
    seen_at: datetime | None
    language: str | None
    source_country: str | None
    location: str | None = None