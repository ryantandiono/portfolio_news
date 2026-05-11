import os
import json
import pandas as pd
import yfinance as yf
from gnews import GNews

# 1. PATHING
session_logs_dir = os.path.join(os.getcwd(), '.agent_memory', 'session_logs')
os.makedirs(session_logs_dir, exist_ok=True)

portfolio_path = os.path.join(session_logs_dir, 'portfolio.json')
prices_path = os.path.join(session_logs_dir, 'prices.json')
news_path = os.path.join(session_logs_dir, 'raw_news.json')

# 2. READ portfolio.json
try:
    with open(portfolio_path, 'r') as f:
        portfolio = json.load(f)
    quantities = {item['ticker']: item.get('quantity', 0) for item in portfolio}
except (FileNotFoundError, json.JSONDecodeError, KeyError) as e:
    raise RuntimeError(f"Failed to load or parse portfolio.json: {e}")

# 3. DATA FETCH
tickers = list(quantities.keys())
close_prices = pd.DataFrame()

for ticker in tickers:
    try:
        # Handle .JK (Indonesian) tickers — yfinance supports them directly
        stock = yf.Ticker(ticker)
        hist = stock.history(period='60d')
        if hist.empty:
            raise ValueError(f"No price data for {ticker}")
        # Force index to string date format
        hist.index = hist.index.strftime('%Y-%m-%d')
        close_prices[ticker] = hist['Close']
    except Exception as e:
        print(f"Warning: Failed to fetch data for {ticker}: {e}")
        # Insert NaN column to preserve alignment
        close_prices[ticker] = pd.NA

# Align and fill missing dates
if not close_prices.empty:
    close_prices = close_prices.ffill().bfill()
else:
    raise RuntimeError("No valid price data fetched for any ticker.")

# 4. MTM MATH
total_usd = 0.0
asset_data = {}
weights = {}

# IDR/USD exchange rate — use fixed realistic rate; in production, fetch dynamically
IDR_TO_USD = 0.000065  # ~15,385 IDR per USD

for ticker in tickers:
    try:
        series = close_prices[ticker].dropna()
        if len(series) < 2:
            continue
        latest_price = float(series.iloc[-1])
        prev_price = float(series.iloc[-2])
        qty = quantities.get(ticker, 0)
        
        mtm = latest_price * qty
        if ticker.endswith('.JK'):
            mtm *= 100  # lots of 100 shares
            mtm *= IDR_TO_USD  # convert IDR → USD
        
        total_usd += mtm
        asset_data[ticker] = {
            "price": round(latest_price, 4),
            "change_pct": round(((latest_price - prev_price) / prev_price) * 100, 4),
            "weight": 0.0  # placeholder
        }
        weights[ticker] = mtm
    except (ValueError, ZeroDivisionError, TypeError) as e:
        print(f"Warning: Skipping MTM calc for {ticker}: {e}")
        asset_data[ticker] = {
            "price": 0.0,
            "change_pct": 0.0,
            "weight": 0.0
        }
        weights[ticker] = 0.0

# Normalize weights
if total_usd != 0:
    for ticker in asset_data:
        asset_data[ticker]["weight"] = round(weights[ticker] / total_usd, 6)
else:
    for ticker in asset_data:
        asset_data[ticker]["weight"] = 0.0

# 5. RISK DESK
returns = close_prices.pct_change().dropna()
if returns.empty:
    corr_matrix = {}
    vol_pct = 0.0
else:
    corr_matrix = returns.corr().round(2).to_dict()
    port_returns = pd.Series(0.0, index=returns.index)
    for t in returns.columns:
        w = asset_data.get(t, {}).get("weight", 0.0)
        port_returns += returns[t] * w
    vol_pct = float(port_returns.std() * (252**0.5) * 100) if len(port_returns) > 1 else 0.0

# 6. SAVE SCHEMA
output = {
    "TOTAL_USD": round(total_usd, 2),
    "ASSETS": asset_data,
    "RISK_METRICS": {
        "correlation_matrix": corr_matrix,
        "volatility_pct": round(vol_pct, 4)
    }
}

with open(prices_path, 'w') as f:
    json.dump(output, f, indent=2)

# 7. NEWS: Search GNews using `name` from portfolio
try:
    # Extract names (fallback to ticker if name missing)
    search_terms = []
    for item in portfolio:
        name = item.get('name', item.get('ticker', ''))
        if name and isinstance(name, str) and name.strip():
            search_terms.append(name.strip())
    
    # Deduplicate and limit to avoid rate limits
    search_terms = list(set(search_terms))[:5]
    
    google_news = GNews(max_results=5)
    all_news = []
    
    for term in search_terms:
        try:
            articles = google_news.get_news(term)
            for a in articles:
                # Clean article dict to avoid serialization issues
                clean_article = {
                    "title": a.get("title", ""),
                    "description": a.get("description", ""),
                    "published_date": a.get("published date", ""),
                    "url": a.get("url", ""),
                    "publisher": a.get("publisher", {}).get("title", "") if isinstance(a.get("publisher"), dict) else ""
                }
                all_news.append(clean_article)
        except Exception as e:
            print(f"Warning: Failed to fetch news for '{term}': {e}")
    
    # Save raw_news.json
    with open(news_path, 'w') as f:
        json.dump(all_news, f, indent=2)
        
except Exception as e:
    print(f"Warning: Failed to fetch or save news: {e}")
    # Still write empty list to ensure file exists
    with open(news_path, 'w') as f:
        json.dump([], f, indent=2)