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

    # TASK 1: THE SCOUT
    scout_task = "Generate the Python script to fetch the market data and calculate risk metrics. Strictly follow the math, pathing, and JSON schema directives defined in your scout_rules."
    
    if ensure_and_run("Scout", scout_task, "01_scout_layer/src/news_fetcher.py"):
        
        # TASK 2: THE EDITOR
        editor_task = "Generate the Python script to synthesize the portfolio metrics and call the Qwen API. Strictly follow the layout, API constraints, and archiving directives defined in your editor_rules."
        
        if ensure_and_run("Editor", editor_task, "02_editor_layer/src/summarizer.py"):
            
            # TASK 3: THE POSTMASTER
            postmaster_task = "Generate the Python script to email the compiled final_newsletter.txt. Follow your postmaster_rules exactly."
            
            ensure_and_run("Postmaster", postmaster_task, "03_delivery_layer/src/email_sender.py")