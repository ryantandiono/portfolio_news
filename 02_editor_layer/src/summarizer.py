import os
import json
from datetime import datetime
from typing import Dict, Any
from openai import OpenAI

# Read 'prices.json' and 'raw_news.json'
try:
    with open('prices.json', 'r') as f:
        prices_data: Dict[str, Any] = json.load(f)
except FileNotFoundError:
    raise FileNotFoundError("prices.json not found.")

try:
    with open('raw_news.json', 'r') as f:
        news_data: str = f.read()
        if not news_data:
            news_data = "No news found."
except FileNotFoundError:
    news_data = "No news found."

# Initialize final_text
today_date = datetime.now().strftime('%Y-%m-%d')
final_text = f'**MARKET SNAPSHOT | {today_date}**\nTotal Portfolio Value: ${prices_data["TOTAL_USD"]:,.2f}\n\n'

# Assets loop
for ticker, asset in prices_data.get("ASSETS", {}).items():
    weight = asset.get("weight", 0)
    price = asset.get("price", 0)
    change = asset.get("change", 0)
    final_text += f'* **{ticker}** ({weight*100:.1f}%): {price:,.2f} ({change:+.2f}%)\n'

# Separator
final_text += '\n---\n\n### INSTRUMENT SUMMARIES\n\n'

# System prompt
system_prompt = """
You are a Portfolio Manager. Write a 1-2 sentence summary of recent news/sentiment for each of the core assets in the portfolio based on the provided news data. Translate any Bahasa Indonesia news to English.
Use EXACTLY this format:
**[TICKER]** | [🟢 Bullish / 🔴 Bearish / ⚪ Neutral]
[1-2 sentence PM summary]

CRITICAL FALLBACK: If the provided news data is empty or lacks specific information for an asset, use your internal knowledge to summarize the general market sentiment for that asset. Do NOT output a blank response.
"""

# Call AI
client = OpenAI(api_key=os.getenv("POE_API_KEY"), base_url="https://dashscope-intl.aliyuncs.com/compatible-mode/v1")
try:
    response = client.chat.completions.create(
        model="qwen-max",
        messages=[{"role": "system", "content": system_prompt}, {"role": "user", "content": str(news_data)}]
    )
    ai_response = response.choices[0].message.content
    if not ai_response or ai_response.strip() == "":
        ai_response = "⚠️ AI returned an empty string. Fallback triggered."
except Exception as e:
    ai_response = f"⚠️ AI call failed: {e}. Fallback triggered."

# Archive paths
timestamp = datetime.now().strftime('%Y-%m-%d_%H-%M')
newsletter_path = '.agent_memory/session_logs/final_newsletter.txt'
prices_path = '.agent_memory/session_logs/prices.json'
archive_newsletter_path = f'.agent_memory/archive/newsletter_{timestamp}.txt'
archive_prices_path = f'.agent_memory/archive/prices_{timestamp}.json'

# Ensure the .agent_memory/session_logs and .agent_memory/archive directories exist
os.makedirs('.agent_memory/session_logs', exist_ok=True)
os.makedirs('.agent_memory/archive', exist_ok=True)

# Append AI response to final_text
final_text += ai_response

# Save & archive
with open(newsletter_path, 'w') as f:
    f.write(final_text)
with open(archive_newsletter_path, 'w') as f:
    f.write(final_text)
with open(prices_path, 'w') as f:
    json.dump(prices_data, f, indent=4)
with open(archive_prices_path, 'w') as f:
    json.dump(prices_data, f, indent=4)