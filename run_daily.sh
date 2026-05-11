#!/bin/bash

# Navigate to your project root
cd /Users/ryan/vscode/personal_projects/portfolio_news

# Execute the orchestrator using your exact Pyenv path
/Users/ryan/.pyenv/versions/3.10.13/bin/python orchestrator.py

# Create an archive directory if it doesn't exist
mkdir -p .agent_memory/archive

# Get the current date and time (e.g., 2026-05-01_08-00)
TIMESTAMP=$(date +"%Y-%m-%d_%H-%M")

# Save a permanent historical copy of the prices and the newsletter
cp .agent_memory/session_logs/prices.json .agent_memory/archive/prices_${TIMESTAMP}.json
cp .agent_memory/session_logs/final_newsletter.txt .agent_memory/archive/newsletter_${TIMESTAMP}.txt