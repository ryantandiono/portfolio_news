# 🧞 Mini-Aladdin: Agentic Portfolio News Desk

An autonomous, agent-driven quantitative research pipeline. Mini-Aladdin uses Alibaba's Qwen LLMs to dynamically write, execute, and self-correct Python scripts that fetch market data, calculate portfolio risk metrics, analyze news sentiment, and deliver a daily briefing to your inbox.

## ✨ Key Features

* **Institutional Risk Desk:** Calculates 60-day annualized portfolio volatility and cross-asset correlation matrices using `pandas` and `yfinance`. Automatically handles weekend time-series gaps between 24/7 crypto and standard equities.
* **Autonomous Code Generation:** The central `orchestrator.py` prompts the AI to build the pipeline scripts from scratch.
* **Self-Healing Test/Fix Loop:** If a generated script throws an error, the orchestrator feeds the traceback back to the AI for automatic debugging.
* **"Markdown Brains" Architecture:** Agent logic, rules, and prompts are stored in plain `.md` files. To change how the AI calculates math or writes sentiment, you edit a text file, not Python code.
* **Dynamic Whitelisting:** Prevents AI hallucinations by forcing it to only analyze tickers explicitly held in your portfolio.

## 🏗️ Architecture

The project is driven by `orchestrator.py`, which manages three distinct AI agents:

1. **The Scout (01_scout_layer):** Reads local portfolio configurations, fetches 60-day historical pricing, aligns timezones, calculates weights and correlation matrices, and scrapes targeted market news using `GNews`.
2. **The Editor (02_editor_layer):** Acts as a Chief Risk Officer (CRO). Formats quantitative metrics into Markdown tables and uses `qwen-max` to write concise sentiment summaries based on the scraped news and correlation data.
3. **The Postmaster (03_delivery_layer):** Compiles the final report and securely dispatches it via SMTP SSL.

All generated data and reports are automatically timestamped and saved into an `.agent_memory/archive/` directory for historical tracking.

## 📁 Folder Structure

```text
PORTFOLIO_NEWS/
├── .agent_memory/              
│   ├── archive/                # Historical timestamps (e.g., prices_2026-05-11_16-49.json)
│   ├── session_logs/           # Active working directory for the current daily run
│   │   ├── final_newsletter.txt# The compiled output
│   │   ├── portfolio.json      # Source of truth for current holdings
│   │   ├── prices.json         # Real-time pricing, weights, and correlation matrices
│   │   └── raw_news.json       # Scraped news data
│   └── skills/                 # The "Brains" (Markdown files defining AI rules)
│       ├── core_directive.md
│       ├── editor_rules.md
│       ├── postmaster_rules.md
│       └── scout_rules.md
├── 01_scout_layer/             
├── 02_editor_layer/            
├── 03_delivery_layer/          
├── .env                        # SECRETS (POE_API_KEY, GMAIL_APP_PASSWORD)
├── .gitignore                  
├── orchestrator.py             # Mission Control: The self-healing agent loop
└── README.md