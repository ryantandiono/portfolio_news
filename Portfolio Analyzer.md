# Portfolio Analyzer: Institutional-Grade Portfolio Risk & Macro Reporting

## Executive Summary
Portfolio Analyzer is a sophisticated, single-user (with multi-tenant SaaS capabilities) financial dashboard designed to bring institutional-style portfolio risk analysis and macroeconomic reporting to the modern investor. The goal of this project was to bridge the gap between complex quantitative analysis tools and an intuitive, elegant user experience, empowering users to understand their portfolio's risk profile, visualize asset allocation, and receive AI-driven, professional-grade market intelligence. 

## What We Built
We engineered a full-stack, modern web application utilizing a robust monorepo architecture:
- **Backend (FastAPI & PostgreSQL):** A high-performance, asynchronous Python backend that handles authentication, portfolio state management, and orchestrates complex financial calculations. It uses SQLAlchemy for database management and Alembic for migrations.
- **Frontend (Next.js & React):** A sleek, dark-themed dashboard inspired by top-tier financial platforms. It provides interactive data visualization using Recharts and a seamless user experience.
- **Quant Engine (Python/Pandas/yfinance):** A dedicated computational package responsible for Mark-to-Market (MTM) valuations, accurate currency conversions, volatility calculations, Monte Carlo simulations, and scenario stress tests.
- **AI & Automation Pipeline:** A deeply integrated AI layer using Qwen 3.6 Flash and GNews to generate institutional-grade macro reports, delivered automatically via a Python `smtplib` workflow to the user's inbox.

## Key Features & Capabilities

### 1. Comprehensive Portfolio Management & Mark-to-Market
- **Dynamic Asset Tracking:** Users can build and manage their portfolios with various assets (equities, crypto, etc.) across different currencies.
- **Live Spot Pricing & FX Conversion:** The engine automatically fetches live market data via Yahoo Finance, seamlessly handling complex FX pair conventions (e.g., automatically detecting `.JK` suffixes for Indonesian Rupiah and applying correct division/multiplication rules) to provide an accurate Total Value in USD.
- **Historical Snapshotting:** A dedicated "History" module allows users to save point-in-time snapshots of their portfolio. Users can view how their allocation, total value, and annualized volatility have evolved over time, complete with interactive pie charts for each historical state.

### 2. Advanced Risk Analytics
- **Volatility & Correlation:** Calculates annualized volatility against benchmark indices (e.g., SPY) and assesses the risk profile of the holdings.
- **Monte Carlo Simulations:** Projects potential future portfolio trajectories using stochastic modeling, providing probabilistic bounds for future wealth.
- **Scenario Stress Testing:** Allows users to simulate how their portfolio would react to custom macro shocks (e.g., a 10% market drop) across different asset classes.

### 3. Institutional Macro Email Briefings
- **AI-Powered Intelligence:** Instead of generic news feeds, the platform uses a highly tuned LLM (Qwen 3.6 Flash) acting as a "Macro Quant Analyst."
- **Context-Aware Summaries:** The AI is fed real-time spot prices from the portfolio analysis and recent news articles. It synthesizes this into an actionable "BLUF" (Bottom Line Up Front) executive summary, detailing macro dynamics, asset impacts, and conditional risk triggers.
- **Automated Delivery:** Users can trigger these reports on-demand from the dashboard or set up a CLI/cron job to automatically email them the latest macro briefing formatted in professional HTML.

### 4. Flexible Architecture (SaaS to Private Tool)
- **Personal Gatekeeper:** Originally architected as a SaaS with Clerk auth and Stripe billing, the system features a robust "Personal Mode" pivot. This wraps the application in a global password gate (using session storage and API headers) for secure, single-user operation without the overhead of third-party SaaS dependencies, all while retaining the premium UI/UX.

## Conclusion
Portfolio Analyzer is not just a tracker; it's a comprehensive risk management and market intelligence platform. It successfully merges robust quantitative backend processing with an elegant Next.js frontend, crowned with a fully automated AI reporting pipeline, making it an invaluable tool for data-driven investing.
