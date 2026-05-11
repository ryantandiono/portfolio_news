import os
import re
import json
import subprocess
from typing import Any, List
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

# Initialize Qwen Client
client = OpenAI(
    api_key=os.getenv("POE_API_KEY"), 
    base_url="https://dashscope-intl.aliyuncs.com/compatible-mode/v1",
    timeout=60.0 
)

# Toggle this to True if you want to force the AI to rewrite ALL scripts
FORCE_REBUILD = False 

def extract_and_save(ai_text: str, file_path: str) -> bool:
    """Finds the Python code block in the AI's response and saves it."""
    code_match = re.search(r"```python\n(.*?)\n```", ai_text, re.DOTALL)
    if code_match:
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        with open(file_path, "w") as f:
            f.write(code_match.group(1))
        return True
    return False

def call_agent_with_test_loop(agent_name: str, task: str, target_file: str, max_retries: int = 3) -> bool:
    """Sends the task to the agent and runs an autonomous test/fix loop."""
    model_name = "qwen-max" if agent_name == "Editor" else "qwen-plus"
    
    try:
        with open(".agent_memory/skills/core_directive.md", "r") as f:
            core_directive = f.read()
        with open(f".agent_memory/skills/{agent_name.lower()}_rules.md", "r") as f:
            agent_rules = f.read()
    except FileNotFoundError as e:
        print(f"❌ Missing rules for {agent_name}: {e}")
        return False

    conversation_history: List[Any] = [
        {"role": "system", "content": f"{core_directive}\n\n{agent_rules}"}
    ]
    
    current_prompt = task
    
    for attempt in range(max_retries):
        print(f"🚀 {agent_name} building '{target_file}' (Attempt {attempt + 1})...")
        conversation_history.append({"role": "user", "content": current_prompt})
        
        try:
            response = client.chat.completions.create(
                model=model_name,
                messages=conversation_history,
                temperature=0.2
            )
            ai_msg = response.choices[0].message.content or ""
            conversation_history.append({"role": "assistant", "content": ai_msg})
            
            if extract_and_save(ai_msg, target_file):
                result = subprocess.run(["python3", target_file], capture_output=True, text=True, timeout=60)
                
                if result.returncode == 0:
                    print(f"✅ {agent_name} code built and ran successfully!")
                    return True
                else:
                    print(f"⚠️ {agent_name} code crashed. Sending error back for auto-fix...")
                    current_prompt = f"The code crashed with this error:\n{result.stderr}\nFix it and return the FULL updated code inside ```python blocks."
            else:
                current_prompt = "You failed to wrap the code in ```python blocks. Rewrite correctly."
        
        except Exception as e:
            print(f"⏰ Connection/Timeout Error: {e}")
            
    return False

def ensure_and_run(agent_name: str, task: str, target_file: str) -> bool:
    """Checks if code exists. If not, builds it. If yes, runs it."""
    if not os.path.exists(target_file) or FORCE_REBUILD:
        # File missing (or rebuild forced), let AI build and test it
        return call_agent_with_test_loop(agent_name, task, target_file)
    else:
        # File exists, save tokens and just run it locally
        print(f"⏩ {target_file} already exists. Skipping AI generation.")
        print(f"⚙️ Running existing {agent_name} script...")
        result = subprocess.run(["python3", target_file], capture_output=True, text=True)
        if result.returncode == 0:
            print(f"✅ {agent_name} execution complete!")
            return True
        else:
            print(f"❌ Existing {agent_name} code failed during execution:\n{result.stderr}")
            return False

# --- MISSION CONTROL ---
if __name__ == "__main__":
    print("Initiating Personal News Desk Sequence...")
    os.makedirs(".agent_memory/session_logs", exist_ok=True)
    
    portfolio_path = ".agent_memory/session_logs/portfolio.json"
    if not os.path.exists(portfolio_path) or FORCE_REBUILD:
        # Quantity-based input: 131 lots for BBCA, fractional for BTC
        dummy_portfolio = [
            {"ticker": "BTC-USD", "name": "Bitcoin market news", "quantity": 0.12759996, "type": "crypto", "currency": "USD"},
            {"ticker": "PAXG-USD", "name": "Gold market news", "quantity": 0.3241755, "type": "crypto", "currency": "USD"},
            {"ticker": "BBCA.JK", "name": "Berita Saham BBCA", "quantity": 131, "type": "stock", "currency": "IDR"},
            {"ticker": "URA", "name": "Global X Uranium ETF URA Market News", "quantity": 15, "type": "stock", "currency": "USD"}
        ]
        with open(portfolio_path, "w") as f:
            json.dump(dummy_portfolio, f, indent=4)
        print(f"📝 Created/Updated sample {portfolio_path}")

    # TASK 1: THE SCOUT (Smart Multipliers & Explicit News Queries)
    scout_task = """
    Write a Python script using yfinance and GNews.
    1. Read '.agent_memory/session_logs/portfolio.json'.
    2. For each ticker, fetch 7 days of history (period='7d').
    3. PRICE: Get 'price' from the last valid non-NaN close (iloc[-1]) and 'prev_price' from iloc[-2] for % change.
    4. MULTIPLIER: Use 100 ONLY if the ticker ends in '.JK'. For all others, use 1.
    5. FX: If 'currency' is 'IDR', fetch 'IDR=X' to get the rate. 
    6. USD MTM: Calculate usd_mtm = (quantity * multiplier * price) / (fx_rate if IDR else 1).
    7. SAVE: Write to 'prices.json' as {"TOTAL_USD": sum_mtm, "ASSETS": {"TICKER": {"price": p, "change": c, "weight": usd_mtm/sum_mtm, "quantity": q}}}.
    8. NEWS: Search GNews using the exact string in the 'name' field (period='3d', max_results=3). Scrape with newspaper3k. Save to 'raw_news.json'.
    9. Print 'Scout data gathered'.
    """
    if ensure_and_run("Scout", scout_task, "01_scout_layer/src/news_fetcher.py"):
        
        # TASK 2: THE EDITOR (Balanced Synthesis, Fallback & Explicit API)
        editor_task = """
        Write a Python script using ONLY the modern OpenAI v1.0.0+ syntax.
        1. Read 'prices.json' into `prices_data`, and 'raw_news.json' into `news_data`. If 'raw_news.json' is missing or empty, set `news_data = "No news found."`
        2. TOP SECTION: Construct a string variable called `final_text`. Start it with: '**MARKET SNAPSHOT | {today_date}**\\nTotal Portfolio Value: ${prices_data["TOTAL_USD"]:,.2f}\\n\\n'
        3. ASSETS LOOP: `for ticker, asset in prices_data.get("ASSETS", {}).items():`
           Append exactly: '* **{ticker}** ({weight*100:.1f}%): {price:,.2f} ({change:+.2f}%)\\n'
        4. SEPARATOR: Append '\\n---\\n\\n### INSTRUMENT SUMMARIES\\n\\n' to `final_text`.
        5. SYSTEM PROMPT: 'You are a Portfolio Manager. Write a 1-2 sentence summary of recent news/sentiment for each of the core assets in the portfolio based on the provided news data. Translate any Bahasa Indonesia news to English.
           Use EXACTLY this format:
           **[TICKER]** | [🟢 Bullish / 🔴 Bearish / ⚪ Neutral]
           [1-2 sentence PM summary]
           
           CRITICAL FALLBACK: If the provided news data is empty or lacks specific information for an asset, use your internal knowledge to summarize the general market sentiment for that asset. Do NOT output a blank response.'
        6. CALL AI: You MUST initialize the client exactly like this: `client = OpenAI(api_key=os.getenv("POE_API_KEY"), base_url="https://dashscope-intl.aliyuncs.com/compatible-mode/v1")`. Do NOT check for or use OPENAI_API_KEY. Call `client.chat.completions.create(model="qwen-max", ...)` passing `str(news_data)` as the user message.
        7. FAIL-SAFE: `ai_response = response.choices[0].message.content`. If `not ai_response` or `ai_response.strip() == ""`, set `ai_response = "⚠️ AI returned an empty string. Fallback triggered."`
        8. ARCHIVE PATHS: Extract the current timestamp in the format `YYYY-MM-DD_HH-MM`.
           Define main paths: `newsletter_path = '.agent_memory/session_logs/final_newsletter.txt'`, `prices_path = '.agent_memory/session_logs/prices.json'`.
           Define archive paths: `archive_newsletter_path = f'.agent_memory/archive/newsletter_{timestamp}.txt'`, `archive_prices_path = f'.agent_memory/archive/prices_{timestamp}.json'`.
        9. SAVE & ARCHIVE:
           - Ensure the `.agent_memory/archive` directory exists (`os.makedirs`).
           - Append `ai_response` to `final_text`.
           - Write `final_text` to BOTH `newsletter_path` and `archive_newsletter_path`.
           - Copy the contents of `prices.json` (from step 1) and write it to `archive_prices_path`.
        """
        if ensure_and_run("Editor", editor_task, "02_editor_layer/src/summarizer.py"):
            
            # TASK 3: THE POSTMASTER
            postmaster_task = """
            Write a Python script to email the newsletter.
            1. Use 'from datetime import datetime'. Target email is 'ryantandionoo@gmail.com'.
            2. Read '.agent_memory/session_logs/final_newsletter.txt'. If missing, crash with error.
            3. Set subject: f"Daily Portfolio Briefing | {datetime.now().strftime('%d %b %Y')}".
            4. AUTH: Use smtplib.SMTP_SSL('smtp.gmail.com', 465). Log in with 'ryantandionoo@gmail.com' and os.getenv('GMAIL_APP_PASSWORD').
            5. SEND: Send the email. If an exception occurs, print it and sys.exit(1) so the orchestrator knows it failed.
            6. Print 'Email dispatched successfully'.
            """
            
            ensure_and_run("Postmaster", postmaster_task, "03_delivery_layer/src/email_sender.py")