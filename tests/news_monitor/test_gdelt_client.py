import unittest
from urllib.error import HTTPError
from unittest.mock import patch
from datetime import datetime, timezone

from agents.news_monitor.gdelt_client import (
    API_ENDPOINT,
    GDELTError,
    _parse_seen_at,
    fetch_articles,
    parse_article_results,
)
from agents.news_monitor.location import is_local_state


class GDELTClientTests(unittest.TestCase):
    def test_parses_article_metadata_without_body_text(self):
        articles = parse_article_results({
            "articles": [{
                "title": "A headline",
                "url": "https://news.example/story/1",
                "domain": "News.Example",
                "seendate": "20261202T053000Z",
                "language": "English",
                "sourcecountry": "IN",
            }]
        })
        self.assertEqual(len(articles), 1)
        article = articles[0]
        self.assertEqual(article.title, "A headline")
        self.assertEqual(article.source, "news.example")
        self.assertEqual(
            article.seen_at,
            datetime(2026, 12, 2, 5, 30, tzinfo=timezone.utc),
        )
        self.assertFalse(hasattr(article, "body"))

    def test_skips_invalid_and_duplicate_articles(self):
        articles = parse_article_results({
            "articles": [
                {"title": "No URL"},
                {"title": "Unsafe", "url": "file:///private.txt"},
                {"title": "A headline", "url": "https://news.example/story/1"},
                {"title": "Duplicate", "url": "https://news.example/story/1"},
            ]
        })
        self.assertEqual([article.title for article in articles], ["A headline"])

    def test_rejects_unexpected_payload(self):
        with self.assertRaises(GDELTError):
            parse_article_results({"message": "not an article response"})

    def test_parses_seen_date_and_handles_missing_date(self):
        self.assertEqual(
            _parse_seen_at("20261202T053000Z"),
            datetime(2026, 12, 2, 5, 30, tzinfo=timezone.utc),
        )
        self.assertIsNone(_parse_seen_at(None))
        self.assertIsNone(_parse_seen_at("not a date"))

    def test_rejects_invalid_search_arguments_before_network_call(self):
        with self.assertRaises(ValueError):
            fetch_articles(" ")
        with self.assertRaises(ValueError):
            fetch_articles("India", max_records=251)
        with self.assertRaises(ValueError):
            fetch_articles("India", timespan="yesterday")


    def test_http_429_is_reported_as_rate_limit(self):
        http_error = HTTPError(
            API_ENDPOINT,
            429,
            "Too Many Requests",
            {"Retry-After": "12"},
            None,
        )
        with patch("agents.news_monitor.gdelt_client.urlopen", side_effect=http_error):
            with self.assertRaisesRegex(GDELTError, "rate-limited.*12 seconds"):
                fetch_articles("Andhra Pradesh")


class LocalStateTests(unittest.TestCase):
    def test_andhra_pradesh_is_local(self):
        self.assertTrue(is_local_state("Andhra Pradesh"))
        self.assertTrue(is_local_state("  ANDHRA   PRADESH "))

    def test_other_recognized_state_is_not_local(self):
        self.assertFalse(is_local_state("Telangana"))

    def test_unknown_state_needs_review(self):
        self.assertIsNone(is_local_state("India"))
        self.assertIsNone(is_local_state(None))


if __name__ == "__main__":
    unittest.main()