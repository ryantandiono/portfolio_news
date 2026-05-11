import os
import json
import pandas as pd
from openai import OpenAI
from dotenv import load_dotenv
from datetime import datetime

# Load environment variables
load_dotenv(os.path.join(os.getcwd(), '.env'))

# Define paths
base_path = os.path.join(os.getcwd(), '.agent_memory/session_logs')
prices_path = os.path.join(base_path, 'prices.json')
news_path = os.path.join(base_path, 'raw_news.json')

# Read files
try:
    with open(prices_path, 'r') as f:
        prices_data = json.load(f)
except FileNotFoundError:
    prices_data = {}

try:
    with open(news_path, 'r') as f:
        news_data = json.load(f)
except FileNotFoundError:
    news_data = "No news found."

# Construct final text
today_date = datetime.now().strftime('%Y-%m-%d')
final_text = f'**MARKET SNAPSHOT | {today_date}**\nTotal Portfolio Value: ${prices_data.get("TOTAL_USD", 0):,.2f}\n'
port_vol = prices_data.get("RISK_METRICS", {}).get("volatility_pct", 0)
final_text += f'3-Month Annualized Volatility: {port_vol:.2f}%\n\n'

# Assets loop
for ticker, asset in prices_data.get("ASSETS", {}).items():
    weight = asset.get("weight", 0)
    price = asset.get("price", 0)
    change_pct = asset.get("change_pct", 0)
    final_text += f'* **{ticker}** ({weight*100:.1f}%): {price:,.2f} ({change_pct:+.2f}%)\n'

# Correlation matrix
correlation_matrix = prices_data.get("RISK_METRICS", {}).get("correlation_matrix", {})
if correlation_matrix:
    df = pd.DataFrame(correlation_matrix)
    final_text += '\n### 📊 CORRELATION MATRIX\n\n' + df.to_markdown()
else:
    final_text += '\n### 📊 CORRELATION MATRIX\n\nMatrix data unavailable.\n'

# System prompt
allowed_tickers = ', '.join(prices_data.get("ASSETS", {}).keys())
system_prompt = f'You are a Portfolio Manager. Translate Bahasa to English. Write 1-2 sentence sentiment for ONLY these tickers: [{allowed_tickers}].'

# Call AI
client = OpenAI(api_key=os.getenv("POE_API_KEY"), base_url="https://dashscope-intl.aliyuncs.com/compatible-mode/v1")
try:
    response = client.chat.completions.create(
        model="qwen-max",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": str(news_data)}
        ]
    )
    ai_response = response.choices[0].message.content
except Exception as e:
    ai_response = f"Error calling AI: {str(e)}"

# Append AI response to final text
final_text += '\n### NEWS SENTIMENT\n\n' + ai_response

# Save to file
final_newsletter_path = os.path.join(base_path, 'final_newsletter.txt')
with open(final_newsletter_path, 'w') as f:
    f.write(final_text)