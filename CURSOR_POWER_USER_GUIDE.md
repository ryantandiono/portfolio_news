# Cursor Power User Guide

A step-by-step guide for using Cursor like a professional AI engineer — written for people who are **not** full-time software developers.

**What this guide covers:** chat modes, rules, skills, MCP connections, hooks, canvas, loops, automations, and daily workflows.

**How to use it:** Read Part 1 first (one sitting). Then pick one “power feature” from Part 2 each week and try the example.

---

## Part 1 — The basics (do this first)

### What Cursor actually is

Think of Cursor as **VS Code + an AI teammate** that can:

- Answer questions about your files
- Edit code and documents for you
- Run terminal commands (when you allow it)
- Connect to outside tools (GitHub, Slack, databases, etc.) through **MCP**

You stay in control: you approve risky actions, you choose what context the AI sees.

---

### Step 1: Learn the three places you talk to AI

| Place | When to use it | Plain analogy |
|-------|----------------|---------------|
| **Chat** (side panel) | Questions, planning, explanations | Asking a colleague at your desk |
| **Agent / Composer** | “Build this,” “fix this,” multi-file work | Handing someone a task list |
| **Tab autocomplete** | While you type in a file | Autocomplete on your phone, but smarter |

**Example — Chat:**

> “Explain what `portfolio_news/README.md` is for in simple terms.”

**Example — Agent:**

> “Add a section to README that explains how to run the API with `make api`. Use the same tone as the rest of the file.”

**Pro habit:** Use **Chat** to think; switch to **Agent** when you want changes applied.

---

### Step 2: Pick the right mode

In Agent/Chat you can switch **mode** (dropdown near the input):

| Mode | What it does | Example prompt |
|------|----------------|----------------|
| **Agent** | Can edit files, run commands, use tools | “Fix the failing test in `tests/test_api.py`” |
| **Ask** | Read-only — explains, no edits | “Why would this API return 404?” |
| **Plan** | Designs approach before coding | “What’s the safest way to add email alerts?” |
| **Debug** | Focused on fixing bugs with evidence | “This endpoint crashes when ticker is empty — find why” |

**Workflow professionals use:**

1. **Plan** or **Ask** when unsure  
2. **Agent** when the plan is clear  
3. **Debug** when something broke and you need root cause  

---

### Step 3: Give the AI the right context (@ mentions)

Type **`@`** in the chat box to attach context:

| @ mention | Use when |
|-----------|----------|
| `@filename` | You care about one file |
| `@folder/` | You care about a whole area |
| `@Codebase` | “Search my project for where X is defined” |
| `@Web` | You need current info from the internet |
| `@Docs` | You want official library docs |

**Example:**

> `@portfolio_news/README.md @src/`  
> “Walk me through how data flows from ingestion to the API. Use a numbered list.”

**Pro habit:** Attach **fewer, sharper** files than dumping the whole repo. The AI works better with focused context.

---

### Step 4: Write prompts that get pro results

Use this template:

```
GOAL: [what you want]
CONTEXT: [project, constraints, audience]
SCOPE: [which files or folders — use @]
DONE WHEN: [how you'll know it's finished]
```

**Weak prompt:**

> “Make it better.”

**Strong prompt:**

> **GOAL:** Add a “Quick start” section to the README.  
> **CONTEXT:** Non-technical readers; project uses `make api`.  
> **SCOPE:** `@README.md` only.  
> **DONE WHEN:** Someone can start the API in under 3 steps without reading other files.

**Other pro phrases:**

- “**Minimal change** — don’t refactor unrelated code.”
- “**Explain before editing**” (Ask mode behavior in Agent).
- “**Run tests after** and fix failures.”
- “**Don’t commit** unless I ask.”

---

### Step 5: User Rules (global preferences)

**Where:** Cursor Settings → **Rules** (or “Rules for AI”).

These apply to **every project**. Use them for how you want the AI to behave, not project-specific tech details.

**Example user rules:**

```markdown
- Use plain language; avoid jargon unless I ask.
- Prefer small, focused changes over large refactors.
- Never commit or push to git unless I explicitly ask.
- When editing markdown, match the tone of existing docs.
```

**When to use:** Communication style, safety (git, secrets), your role (analyst vs developer).

---

## Part 2 — Power features (level up one at a time)

### Feature map (what pros stack together)

```mermaid
flowchart LR
  subgraph daily [Every day]
    Rules[Rules]
    AtContext[@ context]
    Modes[Agent / Ask / Plan]
  end
  subgraph project [Per project]
    ProjRules[Project rules]
    Skills[Skills]
    MCP[MCP servers]
    Hooks[Hooks]
  end
  subgraph advanced [When you need more]
    Canvas[Canvas]
    Loop[Loop]
    Auto[Automations]
  end
  daily --> project
  project --> advanced
```

---

## Rules (project-level memory)

**What they are:** Short instruction files that live **in the repo** so the AI always knows your project conventions.

**Where:** `.cursor/rules/` — each rule is a `.mdc` file.

**When to use:** Coding style, folder structure, “always use our API client,” test commands.

### Step-by-step: create your first project rule

1. In your project root, create folder: `.cursor/rules/`
2. Create file: `.cursor/rules/markdown-docs.mdc`
3. Paste:

```markdown
---
description: How we write markdown in this project
globs: **/*.md
alwaysApply: false
---

# Markdown style

- Use clear headings (## for sections).
- Include runnable commands in code blocks.
- Keep sentences short; audience includes non-engineers.
```

4. Open a `.md` file and ask Agent to edit it — the rule applies when those files are relevant.

| Field | Meaning |
|-------|---------|
| `alwaysApply: true` | Every chat in this project |
| `globs: **/*.py` | Only when working with matching files |
| `description` | Shown in rule picker; helps you remember what it does |

**Example prompt after adding the rule:**

> “Update `Portfolio Analyzer.md` to match our markdown style.”

---

## Skills (repeatable playbooks for the AI)

**What they are:** A folder with `SKILL.md` — a **playbook** the agent reads when a task matches (e.g. “write commit message,” “review my PR,” “fill out this report template”).

**Analogy:** Skills are like **SOP documents** for your AI employee.

| Location | Scope |
|----------|--------|
| `~/.cursor/skills/my-skill/` | All your projects (personal) |
| `.cursor/skills/my-skill/` | This repo only (share with team) |

**Do not** create skills inside `~/.cursor/skills-cursor/` — that folder is for Cursor’s built-in skills only.

### Step-by-step: create a personal skill

1. Create folder: `~/.cursor/skills/portfolio-report/`
2. Create `SKILL.md`:

```markdown
---
name: portfolio-report
description: Draft weekly portfolio summary from project notes and data files. Use when the user asks for a portfolio report, weekly summary, or investor-style update.
disable-model-invocation: true
---

# Portfolio weekly report

## Steps
1. Ask which week/date range if not specified.
2. Read notes from `@Portfolio Analyzer.md` and any CSV the user attaches.
3. Output sections: Highlights, Risks, Positions changed, Next week focus.
4. Use bullet points; max 2 pages; no jargon.

## Output template

# Portfolio report — [date range]

## Highlights
- ...

## Risks
- ...

## Changes
- ...

## Next week
- ...
```

3. In chat, invoke it explicitly:

> “Use the **portfolio-report** skill. Week of May 26. @Portfolio Analyzer.md”

`disable-model-invocation: true` means the skill runs when **you name it**, not silently in the background. Good for reports and one-off workflows.

**Example prompts:**

- “Follow the **portfolio-report** skill for last month.”
- “Create a skill that formats git commit messages — store it in this project under `.cursor/skills/`”

*(You can ask Agent: “Create a skill for X” and it will follow the official skill format.)*

---

## MCP (connect Cursor to outside tools)

**What it is:** **MCP** = “Model Context Protocol.” In plain terms: **plugins that let the AI call external services** — GitHub, Slack, databases, browser, Linear, etc.

**Analogy:** MCP is USB-C for AI tools — one standard port, many devices.

### Step-by-step: add an MCP server

1. Open **Cursor Settings → MCP** (or “Features → MCP”).
2. Click **Add server** (or edit `mcp.json` if you’re comfortable).
3. Pick a server from the gallery **or** paste config from the tool’s docs.
4. Authenticate if prompted (API keys, OAuth).
5. Start a **new** chat and ask:

> “What MCP tools do you have available?”

### Example uses (once connected)

| You want to… | Example prompt |
|--------------|----------------|
| GitHub PR | “Summarize open PRs on my repo and list blockers.” |
| Slack | “Draft a short update for #team from today’s commits.” |
| Database | “Run a read-only query: top 10 tickers by mention count last 7 days.” |
| Browser | “Open localhost:8000/docs and tell me if the health endpoint is documented.” |

**Safety habits:**

- Prefer **read-only** credentials when possible.
- Say: “**Don’t post or send** anything without showing me the draft first.”
- Review tool calls in the UI before approving sensitive actions.

**Troubleshooting:**

- Red/disabled server → check API key in MCP settings.
- “Tool not found” → restart chat after adding a server.
- Auth errors → re-run login for that integration.

---

## Hooks (automatic guardrails and helpers)

**What they are:** Small scripts that run **before or after** the AI does something — e.g. block `rm -rf`, auto-format files, warn on secrets in prompts.

**Analogy:** Hooks are **airport security + conveyor belt** — check before, tidy after.

| Scope | Config file |
|-------|-------------|
| This project only | `.cursor/hooks.json` + `.cursor/hooks/` |
| All projects (you) | `~/.cursor/hooks.json` + `~/.cursor/hooks/` |

### Step-by-step: hook that asks before network commands

1. Create `.cursor/hooks/approve-network.sh`:

```bash
#!/bin/bash
input=$(cat)
command=$(echo "$input" | jq -r '.command // empty')

if echo "$command" | grep -qE 'curl|wget|nc '; then
  echo '{
    "permission": "ask",
    "user_message": "This command may use the network. OK to continue?"
  }'
  exit 0
fi

echo '{ "permission": "allow" }'
```

2. Make it executable: `chmod +x .cursor/hooks/approve-network.sh`

3. Create `.cursor/hooks.json`:

```json
{
  "version": 1,
  "hooks": {
    "beforeShellExecution": [
      {
        "command": ".cursor/hooks/approve-network.sh",
        "matcher": "curl|wget|nc ",
        "failClosed": true
      }
    ]
  }
}
```

4. Save files — Cursor reloads hooks automatically (restart Cursor if needed).
5. Test: ask Agent to `curl https://example.com` — you should get a review prompt.

**Common hook events (simplified):**

| Event | Use for |
|-------|---------|
| `beforeShellExecution` | Approve/deny terminal commands |
| `afterFileEdit` | Auto-format after AI edits |
| `beforeSubmitPrompt` | Block prompts that contain API keys |
| `beforeMCPExecution` | Gate sensitive MCP calls |

**Debug:** Cursor → **Hooks** tab or **Hooks** output channel.

---

## Canvas (rich reports beside chat)

**What it is:** A **live panel** next to chat for charts, tables, timelines — better than huge markdown tables in the thread.

**When to ask for it:**

> “Put this in a **canvas**: error rates by day for the last week.”

**When not to:** Simple one-line answers, quick file edits, “fix this typo.”

**Example prompt (portfolio / analytics work):**

> “Analyze @data/mentions.csv — show top 10 tickers by count and a 30-day trend. Use a canvas with labeled charts.”

---

## Loop (recurring checks in a session)

**What it is:** Run the **same prompt on a schedule** inside your session (e.g. every 5 minutes check CI or logs).

**Syntax:**

```
/loop 5m Check if `make test` passes; if not, summarize failures only.
```

| Interval | Meaning |
|----------|---------|
| `30s` | Every 30 seconds |
| `5m` | Every 5 minutes |
| `2h` | Every 2 hours |

**Example (monitoring a long-running API):**

```
/loop 2m @terminals/ Is the API still up? If the log shows ERROR, explain the last 3 errors only.
```

**Stop:** Tell the agent “stop the loop.”

---

## Automations (scheduled agents outside one chat)

**What they are:** **Cursor Automations** — agents that run on a **trigger** (schedule, GitHub PR, Slack message) without you starting each chat.

**When to use:** Nightly reports, PR summaries, “when someone posts in #alerts, triage it.”

**How to start:**

1. Open **Automations** in Cursor (Agents window / Automations UI).
2. Or ask in chat: “**Create a Cursor automation** that every Monday summarizes portfolio notes and posts a draft to Slack.”

**Example automation ideas for your work:**

| Trigger | Action |
|---------|--------|
| Weekday 7am | Summarize news ingestion logs → email draft |
| New GitHub PR | Summarize diff + test checklist |
| Slack keyword “portfolio” | Draft one-paragraph market context |

Automations are **advanced** — get comfortable with Skills + MCP first.

---

## Background agents & subagents

**What they are:** The main agent can spawn **helpers** (e.g. one explores the codebase, one runs shell commands) for big tasks.

**You don’t configure these manually** — you prompt for parallel work:

> “Explore the repo for all API routes and, in parallel, check if tests cover them. Then give me a gap list.”

**Pro habit:** Break huge asks into **numbered subtasks** so subagents stay focused.

---

## AGENTS.md & .cursorignore

### AGENTS.md (project README for the AI)

Put at repo root. Tells the agent **how this project works** in one page.

**Example `AGENTS.md`:**

```markdown
# Agent guide — portfolio_news

## What this is
News ingestion + API for portfolio-related headlines.

## How to run
- API: `make api`
- Tests: `make test`

## Conventions
- Python 3.11+, use existing patterns in `src/`
- Don’t commit `.env` files

## Before finishing a task
- Run tests if you changed Python code
```

**Prompt:**

> “Read AGENTS.md and add a health-check endpoint following existing patterns.”

### .cursorignore

Like `.gitignore` but for **what the AI should not index/read**.

**Example entries:**

```
.env
secrets/
*.pem
large_data/
```

---

## Part 3 — Professional workflows (copy these)

### Workflow A: Research → document (no code)

1. **Ask mode:** “Explain how institutional risk reports are structured.”
2. Attach `@Portfolio Analyzer.md`
3. **Agent:** “Add a ‘Risk metrics’ section with definitions a non-engineer understands.”
4. Review diff; accept or ask for revisions.

---

### Workflow B: Build a small feature safely

1. **Plan:** “Smallest change to expose `/health` on the API?”
2. **Agent** with `@src/` + project rule for Python
3. “Run tests; fix only what you broke.”
4. You run the app locally; confirm.
5. You commit (or ask: “commit with message describing why”).

---

### Workflow C: Weekly portfolio ops (skills + MCP)

1. Invoke **portfolio-report** skill (see above).
2. Attach data files with `@`.
3. Optional MCP: pull GitHub issues / Slack threads for “what changed.”
4. Export canvas or copy markdown into your doc tool.

---

### Workflow D: Guard sensitive work (hooks + rules)

1. User rule: “Never print API keys; redact secrets.”
2. Hook: `beforeSubmitPrompt` blocks prompts containing `sk-` patterns.
3. `.cursorignore` includes `.env`
4. MCP uses read-only DB role.

---

## Part 4 — 30-day learning path

| Week | Focus | One action |
|------|--------|------------|
| 1 | Prompts + @ context + modes | Rewrite 5 prompts using the GOAL template |
| 2 | User rules + 1 project rule | Add markdown or Python rule in `.cursor/rules/` |
| 3 | One personal skill | `portfolio-report` or commit-message skill |
| 4 | One MCP integration | GitHub or browser for your stack |
| 5 | One hook | `beforeShellExecution` or `afterFileEdit` |
| 6 | Canvas + Loop | Weekly chart in canvas; `/loop` for a monitor |
| 7+ | Automations | One scheduled or PR-triggered automation |

---

## Quick reference cheat sheet

| I want to… | Do this |
|------------|---------|
| Only ask questions | **Ask** mode |
| Plan before code | **Plan** mode |
| Teach AI my style forever | **User Rules** in Settings |
| Teach AI this repo | `.cursor/rules/` + `AGENTS.md` |
| Repeatable report/workflow | **Skill** in `~/.cursor/skills/` |
| Connect Slack/GitHub/DB | **MCP** in Settings |
| Block risky commands | **Hooks** in `.cursor/hooks.json` |
| Charts/tables beside chat | Ask for **canvas** |
| Same check every N minutes | `/loop 5m ...` |
| Run without me in the loop | **Automations** |
| Hide secrets from AI | `.cursorignore` + user rules |

---

## Example mega-prompt (portfolio_news style)

Copy and adapt:

```
@README.md @Portfolio Analyzer.md

GOAL: Align README “Quick start” with how I actually run the project.
CONTEXT: Reader is a smart non-engineer; API runs via `make api`.
SCOPE: README only; minimal edits elsewhere.
RULES: Plain language; no jargon; don’t commit.

Steps:
1. Explain what you’ll change (Ask-style summary first).
2. Apply edits.
3. List manual verification steps for me (commands to run).
```

---

## Getting help from the AI on Cursor itself

You can meta-prompt:

- “Create a **project rule** for how we write Python in this repo.”
- “Create a **skill** for weekly portfolio summaries; store it personally.”
- “Set up a **hook** that runs prettier after you edit `.ts` files.”
- “What **MCP** server should I use for GitHub PR reviews?”

The built-in skills (`create-skill`, `create-hook`, `create-rule`) guide the agent — you benefit even if you never read those files.

---

## Glossary (minimal jargon)

| Term | Plain meaning |
|------|----------------|
| **Agent** | AI that can edit files and run tools |
| **Context window** | How much text the AI can “see” at once — attach less, get better focus |
| **MCP** | Plugin bridge to external tools |
| **Skill** | Saved playbook (`SKILL.md`) |
| **Rule** | Saved preference (user or `.cursor/rules/`) |
| **Hook** | Script that runs before/after AI actions |
| **Canvas** | Side panel for interactive reports |
| **Diff** | Before/after view of file changes — always review before accepting |

---

*Last updated: May 2026. Cursor ships quickly — if a menu name moved, check [cursor.com/docs](https://cursor.com/docs) and ask in chat: “Where is MCP settings in the latest Cursor?”*
