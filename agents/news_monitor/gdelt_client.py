"""Fetch article metadata from GDELT DOC 2.0 without copying article text."""

import json
import re
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

from agents.news_monitor.models import NewsArticle


API_ENDPOINT = "https://api.gdeltproject.org/api/v2/doc/doc"
_MAX_RESPONSE_BYTES = 2_000_000
_TIMESPAN_PATTERN = re.compile(
    r"\d+(?:min|hours|hour|h|days|day|d|weeks|week|w|months|month|m)"
)


class GDELTError(RuntimeError):
    """Raised when GDELT cannot return a usable article list."""


def _parse_seen_at(value: object) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None

    try:
        parsed = datetime.strptime(value, "%Y%m%dT%H%M%SZ")
    except ValueError:
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None

    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _is_http_url(value: object) -> bool:
    if not isinstance(value, str):
        return False
    parsed = urlsplit(value)
    return parsed.scheme in {"http", "https"} and bool(parsed.hostname)


def parse_article_results(payload: object) -> list[NewsArticle]:
    """Validate and normalize GDELT's article-list response."""
    if not isinstance(payload, dict):
        raise GDELTError("GDELT returned a response in an unexpected format.")

    records = payload.get("articles")
    if not isinstance(records, list):
        raise GDELTError("GDELT response did not contain an articles list.")

    articles = []
    seen_urls = set()

    for record in records:
        if not isinstance(record, dict):
            continue

        title = record.get("title")
        url = record.get("url")
        if not isinstance(title, str) or not title.strip() or not _is_http_url(url):
            continue

        normalized_url = url.strip()
        if normalized_url in seen_urls:
            continue
        seen_urls.add(normalized_url)

        domain = record.get("domain")
        if not isinstance(domain, str) or not domain.strip():
            domain = urlsplit(normalized_url).hostname or "unknown"

        language = record.get("language")
        source_country = record.get("sourcecountry")
        articles.append(
            NewsArticle(
                title=title.strip(),
                url=normalized_url,
                source=domain.strip().lower(),
                seen_at=_parse_seen_at(record.get("seendate")),
                language=language if isinstance(language, str) else None,
                source_country=(
                    source_country if isinstance(source_country, str) else None
                ),
            )
        )

    return articles


def fetch_articles(
    query: str,
    *,
    max_records: int = 50,
    timespan: str = "24h",
    timeout_seconds: float = 15.0,
) -> list[NewsArticle]:
    """Fetch recent matching article metadata from GDELT's public DOC API."""
    if not isinstance(query, str) or not query.strip():
        raise ValueError("query must contain text")
    if type(max_records) is not int or not 1 <= max_records <= 250:
        raise ValueError("max_records must be an integer from 1 to 250")
    if not isinstance(timespan, str) or not _TIMESPAN_PATTERN.fullmatch(timespan):
        raise ValueError("timespan must look like 24h, 7d, or 2w")
    if not isinstance(timeout_seconds, (int, float)) or timeout_seconds <= 0:
        raise ValueError("timeout_seconds must be positive")

    params = {
        "query": query.strip(),
        "mode": "ArtList",
        "format": "json",
        "maxrecords": str(max_records),
        "timespan": timespan,
        "sort": "DateDesc",
    }
    request = Request(
        f"{API_ENDPOINT}?{urlencode(params)}",
        headers={"User-Agent": "AI-Agents-News-Monitor/0.1"},
    )

    try:
        with urlopen(request, timeout=timeout_seconds) as response:
            raw_payload = response.read(_MAX_RESPONSE_BYTES + 1)
    except HTTPError as exc:
        if exc.code == 429:
            retry_after = exc.headers.get("Retry-After") if exc.headers else None
            if retry_after:
                message = f"GDELT rate-limited this request (HTTP 429); retry after {retry_after} seconds."
            else:
                message = "GDELT rate-limited this request (HTTP 429). Wait before retrying."
            raise GDELTError(message) from exc
        raise GDELTError(f"GDELT returned HTTP {exc.code}.") from exc
    except (URLError, TimeoutError) as exc:
        raise GDELTError("Could not reach the GDELT API.") from exc

    if len(raw_payload) > _MAX_RESPONSE_BYTES:
        raise GDELTError("GDELT response exceeded the configured size limit.")

    try:
        payload = json.loads(raw_payload.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise GDELTError("GDELT returned invalid JSON.") from exc

    return parse_article_results(payload)

