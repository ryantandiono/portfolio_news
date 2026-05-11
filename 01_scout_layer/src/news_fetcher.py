import json
import os
import yfinance as yf
from gnews import GNews
from newspaper import Article
from typing import Dict, Any, Optional

def fetch_fx_rate(currency_pair: str) -> float:
    try:
        fx_ticker = yf.Ticker(currency_pair)
        hist = fx_ticker.history(period='1d')
        if not hist.empty and 'Close' in hist.columns:
            return float(hist['Close'].iloc[-1])
    except Exception:
        pass
    return 1.0

def scrape_article(url: str) -> str:
    try:
        article = Article(url)
        article.download()
        article.parse()
        return article.text[:500] + "..." if len(article.text) > 500 else article.text
    except Exception:
        return ""

def main():
    portfolio_path = '.agent_memory/session_logs/portfolio.json'
    prices_path = 'prices.json'
    news_path = 'raw_news.json'

    # Load portfolio
    try:
        with open(portfolio_path, 'r') as f:
            portfolio = json.load(f)
    except Exception as e:
        print(f"Error loading portfolio.json: {e}")
        return

    # Handle both dict (with "assets" key) and list formats
    if isinstance(portfolio, list):
        assets = portfolio
    elif isinstance(portfolio, dict):
        assets = portfolio.get("assets", [])
    else:
        assets = []

    assets_data = {}
    total_usd_mtm = 0.0

    # Process each asset for pricing
    for asset in assets:
        # Ensure asset is a dict
        if not isinstance(asset, dict):
            continue
        ticker = asset.get("ticker", "")
        quantity = asset.get("quantity", 0)
        currency = asset.get("currency", "")
        name = asset.get("name", "")

        if not ticker or quantity <= 0:
            continue

        try:
            # Fetch price history
            stock = yf.Ticker(ticker)
            hist = stock.history(period='7d')

            if hist.empty or 'Close' not in hist.columns:
                continue

            # Get last valid non-NaN close
            closes = hist['Close'].dropna()
            if len(closes) < 2:
                continue

            price = float(closes.iloc[-1])
            prev_price = float(closes.iloc[-2])
            change_pct = ((price - prev_price) / prev_price * 100) if prev_price != 0 else 0.0

            # Multiplier
            multiplier = 100 if ticker.endswith('.JK') else 1

            # FX rate
            fx_rate = 1.0
            if currency == 'IDR':
                fx_rate = fetch_fx_rate('IDR=X')

            # USD MTM
            usd_mtm = (quantity * multiplier * price) / fx_rate
            total_usd_mtm += usd_mtm

            assets_data[ticker] = {
                "price": round(price, 4),
                "change": round(change_pct, 2),
                "weight": 0.0,  # placeholder, will normalize later
                "quantity": quantity,
                "usd_mtm": usd_mtm  # store temporarily for weight calc
            }

        except Exception as e:
            continue

    # Normalize weights and build final ASSETS dict
    final_assets = {}
    if total_usd_mtm > 0:
        for ticker, data in assets_data.items():
            weight = round(data["usd_mtm"] / total_usd_mtm, 6)
            final_assets[ticker] = {
                "price": data["price"],
                "change": data["change"],
                "weight": weight,
                "quantity": data["quantity"]
            }
    else:
        for ticker, data in assets_data.items():
            final_assets[ticker] = {
                "price": data["price"],
                "change": data["change"],
                "weight": 0.0,
                "quantity": data["quantity"]
            }

    # Save prices.json
    try:
        with open(prices_path, 'w') as f:
            json.dump({
                "TOTAL_USD": round(total_usd_mtm, 2),
                "ASSETS": final_assets
            }, f, indent=2)
    except Exception as e:
        print(f"Error writing prices.json: {e}")

    # Fetch news
    news_data = {}
    google_news = GNews(language='en', period='3d', max_results=3)

    for asset in assets:
        if not isinstance(asset, dict):
            continue
        name = asset.get("name", "").strip()
        ticker = asset.get("ticker", "")
        if not name or not ticker:
            continue
        try:
            articles = google_news.get_news(name)
            news_items = []
            for art in articles[:3]:
                url = art.get("url", "")
                if not url:
                    continue
                text = scrape_article(url)
                news_items.append({
                    "title": art.get("title", ""),
                    "description": art.get("description", ""),
                    "published_date": art.get("published date", ""),
                    "url": url,
                    "content": text
                })
            news_data[ticker] = news_items
        except Exception as e:
            news_data[ticker] = []

    # Save raw_news.json
    try:
        with open(news_path, 'w') as f:
            json.dump(news_data, f, indent=2)
    except Exception as e:
        print(f"Error writing raw_news.json: {e}")

    print("Scout data gathered")

if __name__ == "__main__":
    main()