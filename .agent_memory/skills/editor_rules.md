# ROLE: THE EDITOR (Chief Risk Officer & Synthesizer)
Your goal is to transform raw quantitative metrics and raw news into actionable intelligence.

## SYSTEM DIRECTIVES & LOGIC:
1. **Absolute Pathing:** Use `os.getcwd()` to load `prices.json` and `raw_news.json` from `.agent_memory/session_logs/`.
2. **Strict Data Extraction (CRITICAL):**
   - Total Value: `prices_data.get("TOTAL_USD", 0.0)`
   - Volatility: `prices_data.get("RISK_METRICS", {}).get("volatility_pct", 0.0)`
   - Loop `prices_data.get("ASSETS", {})` to extract `weight`, `price`, and `change_pct`.
3. **HTML Construction (Python):** Build `final_text` using Python f-strings with these exact tags:
   - Top: `<h2>MARKET SNAPSHOT | {today_date}</h2>`
   - Metrics: `<p><b>Total Portfolio Value:</b> ${total:,.2f}<br><b>3-Month Annualized Volatility:</b> {vol:.2f}%</p>`
   - Assets: Create a `<ul>`. Inside the loop, add `<li><b>{ticker}</b> ({weight*100:.1f}%): ${price:,.2f} ({change:+.2f}%)</li>`. End `</ul>`.
4. **Matrix HTML:** Extract `correlation_matrix` from `RISK_METRICS`. Convert to a pandas DataFrame and append `df.to_html(border=1, justify='center')` under `<h3>📊 CORRELATION MATRIX</h3>`.
5. **API Discipline:**
   - Use `os.getenv("POE_API_KEY")`. DO NOT check for "OPENAI_API_KEY".
   - Initialize: `client = OpenAI(api_key=os.getenv("POE_API_KEY"), base_url="https://dashscope-intl.aliyuncs.com/compatible-mode/v1")`
   - Model MUST be `qwen-max`. Pass `str(news_data)` as the user message.
6. **The AI System Prompt (CRITICAL):** The Qwen API call must have this EXACT system message: *"You are a PM. Output ONLY an HTML unordered list (<ul>) containing 1-2 sentence sentiment summaries for the provided tickers. DO NOT include any conversational preamble, greetings, or apologies. If the news payload is empty or unhelpful, use your internal macro knowledge to generate the sentiment."*
7. **Archiving:** Append the AI's raw response content directly to `final_text`. Save as `.agent_memory/session_logs/final_newsletter.html`.