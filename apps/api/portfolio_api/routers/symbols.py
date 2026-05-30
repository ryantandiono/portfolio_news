"""Yahoo Finance symbol search for ticker autocomplete."""

from __future__ import annotations

import logging
import time
from typing import Annotated

import yfinance as yf
from fastapi import APIRouter, Query

router = APIRouter(prefix="/symbols", tags=["symbols"])
logger = logging.getLogger(__name__)

_CACHE_TTL_SEC = 300
_search_cache: dict[str, tuple[float, list[dict]]] = {}


def _map_quote(quote: dict) -> dict | None:
    symbol = quote.get("symbol")
    if not symbol:
        return None
    short_name = (
        quote.get("shortname")
        or quote.get("longname")
        or quote.get("shortName")
        or quote.get("longName")
    )
    exchange = quote.get("exchDisp") or quote.get("exchange") or ""
    quote_type = quote.get("quoteType") or quote.get("typeDisp") or ""
    return {
        "symbol": str(symbol),
        "short_name": str(short_name) if short_name else None,
        "exchange": str(exchange) if exchange else None,
        "quote_type": str(quote_type) if quote_type else None,
    }


def _search_yahoo(query: str, limit: int) -> list[dict]:
    try:
        search = yf.Search(query, max_results=limit, raise_errors=False)
        quotes = search.quotes or []
    except Exception:
        logger.debug("Symbol search failed for %r", query, exc_info=True)
        return []

    results: list[dict] = []
    for q in quotes[:limit]:
        if not isinstance(q, dict):
            continue
        mapped = _map_quote(q)
        if mapped:
            results.append(mapped)
    return results


@router.get("/search")
async def search_symbols(
    q: Annotated[str, Query(min_length=1, max_length=64)],
    limit: Annotated[int, Query(ge=1, le=20)] = 8,
):
    query = q.strip()
    if not query:
        return []

    cache_key = f"{query.lower()}:{limit}"
    now = time.time()
    cached = _search_cache.get(cache_key)
    if cached and now - cached[0] < _CACHE_TTL_SEC:
        return cached[1]

    results = _search_yahoo(query, limit)
    _search_cache[cache_key] = (now, results)
    return results


@router.get("/meta")
async def symbol_meta(
    symbol: Annotated[str, Query(min_length=1, max_length=32)],
):
    """Listing currency for a Yahoo symbol (e.g. BBCA.JK → IDR)."""
    from quant_engine.data.providers import YFinanceProvider

    sym = symbol.strip().upper()
    if sym.endswith(".JK"):
        return {"symbol": sym, "currency": "IDR"}

    try:
        currency = YFinanceProvider().ticker_currency(sym)
    except Exception:
        logger.debug("Symbol meta failed for %r", sym, exc_info=True)
        currency = "USD"

    return {"symbol": sym, "currency": (currency or "USD").upper()}
