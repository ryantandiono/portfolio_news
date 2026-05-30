"""GNews fetch by company name, recent window."""

from __future__ import annotations

import re
import time
from datetime import datetime, timezone

from gnews import GNews

from quant_engine.models import Holding, NewsArticle
from quant_engine.news.queries import news_search_query

# Shorter window reduces stale headline spot prices in LLM output.
_DEFAULT_PERIOD = "3d"
_DEFAULT_MAX_RESULTS = 5


def _parse_published_sort_key(published: str) -> float:
    """Best-effort recency key (higher = newer). GNews dates are inconsistent."""
    if not published:
        return 0.0
    text = published.strip().lower()
    now = time.time()
    m = re.search(r"\b(\d+)\s*(h|hr|hour|hours)\b", text)
    if m:
        return now - float(m.group(1)) * 3600
    m = re.search(r"\b(\d+)\s*(m|min|minute|minutes)\b", text)
    if m:
        return now - float(m.group(1)) * 60
    m = re.search(r"\b(\d+)\s*(d|day|days)\b", text)
    if m:
        return now - float(m.group(1)) * 86400
    if "just now" in text:
        return now
    for fmt in ("%a, %d %b %Y %H:%M:%S %Z", "%Y-%m-%d", "%d %b %Y"):
        try:
            dt = datetime.strptime(published.strip(), fmt)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt.timestamp()
        except ValueError:
            continue
    return 0.0


def _sort_articles_newest_first(articles: list[dict]) -> list[dict]:
    return sorted(
        articles,
        key=lambda a: _parse_published_sort_key(a.get("published date", "") or ""),
        reverse=True,
    )


def fetch_portfolio_news(
    holdings: list[Holding],
    max_results: int = _DEFAULT_MAX_RESULTS,
    period: str = _DEFAULT_PERIOD,
) -> dict[str, list[NewsArticle]]:
    google_news = GNews(max_results=max_results, period=period)
    raw: dict[str, list[NewsArticle]] = {}

    for h in holdings:
        query = news_search_query(h)
        try:
            articles = google_news.get_news(query) or []
            articles = _sort_articles_newest_first(articles)
            raw[h.ticker] = [
                NewsArticle(
                    title=a.get("title", ""),
                    description=a.get("description", ""),
                    published_date=a.get("published date", ""),
                    url=a.get("url", ""),
                )
                for a in articles[:max_results]
            ]
        except Exception:
            raw[h.ticker] = []

    return raw
