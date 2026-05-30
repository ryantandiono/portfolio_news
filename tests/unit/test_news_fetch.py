"""Tests for GNews query building and article ordering."""

from quant_engine.models import Holding
from quant_engine.news.fetch import _parse_published_sort_key, _sort_articles_newest_first
from quant_engine.news.queries import news_search_query


def test_btc_usd_uses_crypto_price_query():
    h = Holding(ticker="BTC-USD", quantity=0.1, currency="USD", name="Bitcoin")
    q = news_search_query(h)
    assert "Bitcoin" in q
    assert "price" in q.lower() or "cryptocurrency" in q.lower()


def test_sort_articles_prefers_recent_hours():
    articles = [
        {"title": "Old", "published date": "Mon, 01 Jan 2024 12:00:00 GMT"},
        {"title": "New", "published date": "2 hours ago"},
    ]
    sorted_articles = _sort_articles_newest_first(articles)
    assert sorted_articles[0]["title"] == "New"


def test_parse_published_hours_ago():
    assert _parse_published_sort_key("3 hours ago") > _parse_published_sort_key("2 days ago")
