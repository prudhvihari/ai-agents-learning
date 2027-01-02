import os
from datetime import datetime, timezone
import psycopg
from dotenv import load_dotenv

load_dotenv()

def _connect():
    import socket
    url = os.getenv("SUPABASE_DATABASE_URL") or ""
    # Force IPv4 by resolving hostname and replacing it in the URL
    try:
        from urllib.parse import urlparse, urlunparse
        parsed = urlparse(url)
        hostname = parsed.hostname
        if hostname:
            ipv4 = socket.getaddrinfo(hostname, None, socket.AF_INET)[0][4][0]
            netloc = parsed.netloc.replace(hostname, ipv4)
            url = urlunparse(parsed._replace(netloc=netloc))
    except Exception:
        pass
    return psycopg.connect(url)

def setup_table() -> None:
    """Create the sent_articles table if it doesn't exist."""
    with _connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS sent_articles (
                id          SERIAL PRIMARY KEY,
                url         TEXT NOT NULL UNIQUE,
                title       TEXT,
                sent_at     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                recipients  TEXT
            )
        """)
        conn.commit()
    print("Memory table ready.")

def already_sent(url: str) -> bool:
    """Return True if this article URL was already sent before."""
    with _connect() as conn:
        row = conn.execute(
            "SELECT 1 FROM sent_articles WHERE url = %s", (url,)
        ).fetchone()
    return row is not None

def mark_sent(url: str, title: str, recipients: list[str]) -> None:
    """Record an article as sent."""
    with _connect() as conn:
        conn.execute(
            """
            INSERT INTO sent_articles (url, title, sent_at, recipients)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (url) DO NOTHING
            """,
            (url, title, datetime.now(timezone.utc), ",".join(recipients)),
        )
        conn.commit()

def get_sent_today() -> list[dict]:
    """Return all articles sent today (for logging/debugging)."""
    with _connect() as conn:
        rows = conn.execute("""
            SELECT url, title, sent_at
            FROM sent_articles
            WHERE sent_at >= CURRENT_DATE
            ORDER BY sent_at DESC
        """).fetchall()
    return [{"url": r[0], "title": r[1], "sent_at": r[2]} for r in rows]