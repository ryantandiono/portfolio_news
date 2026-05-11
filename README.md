# 🧞 Mini-Aladdin: Agentic Portfolio News Desk

An autonomous, agent-driven quantitative research pipeline. This project uses Alibaba's Qwen LLMs (`qwen-max` and `qwen-plus`) to dynamically write, execute, and self-correct Python scripts that fetch market data, analyze news sentiment, and deliver a daily portfolio briefing to your inbox.

## 🏗️ Architecture

The project is structured into three distinct layers, orchestrated by a central AI manager:

1. **Scout Layer:** Reads local portfolio configurations, fetches live pricing via `yfinance`, and scrapes targeted market news using `GNews` and `newspaper3k`.
2. **Editor Layer:** Formats quantitative metrics (weights, MTM, % change) and utilizes `qwen-max` as a simulated Portfolio Manager to write concise sentiment summaries based on the scraped news. Includes strict whitelisting to prevent AI hallucinations and fallback logic for slow news days.
3. **Delivery Layer:** Compiles the final report and securely dispatches it via SMTP SSL.

All generated data and reports are automatically timestamped and saved into an `.agent_memory/archive/` directory for historical backtesting.

## 🧠 Agentic Features

* **Autonomous Code Generation:** `orchestrator.py` prompts the AI to build the pipeline scripts from scratch.
* **Self-Healing Test/Fix Loop:** If a generated script throws an error, the orchestrator feeds the `stderr` traceback back to the AI for automatic debugging.
* **Whitelist Intelligence:** The Editor agent dynamically extracts exact tickers to firewall the LLM—preventing it from summarizing unowned assets mentioned in the news.
* **Zero-Data Fallback:** If the Scout fails to find relevant news, the Editor uses internal macro-knowledge to generate sentiment, ensuring consistent daily reports.

## 🚀 Setup & Installation

1. **Environment Variables:**
   Create a `.env` file in the root directory (ensure this is in your `.gitignore`!):
   ```env
   POE_API_KEY=your_dashscope_qwen_api_key
   GMAIL_APP_PASSWORD=your_16_char_gmail_app_password