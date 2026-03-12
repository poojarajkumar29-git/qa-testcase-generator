# QA Testcase Generator

Automatically generates structured, Excel-ready QA test cases from a Jira ticket — using linked Confluence documentation and an AI model (OpenAI GPT or Anthropic Claude).

---

## What This Project Does

Given a Jira ticket ID, this tool:

1. **Fetches the Jira ticket** — summary, description, subtasks, linked issues, comments, labels, components
2. **Fetches linked Confluence pages** — any PRD or documentation linked to the ticket
3. **Analyses the full context** — understands scope, user roles, feature flags, client-specific behaviour, API vs UI impact
4. **Generates comprehensive test cases** using an LLM, covering:
   - Core functional scenarios
   - Negative and edge cases
   - Boundary conditions
   - RBAC / role-based scenarios
   - Feature flag enabled vs disabled
   - API and UI validations
   - Error handling scenarios
5. **Exports the output** as a `.xlsx` (Excel) and `.csv` file — ready to import into Zephyr or open directly in Excel

---

## Why Use This

| Without this tool | With this tool |
|---|---|
| QA engineer manually reads ticket + docs | Tool automatically fetches all context |
| Writing test cases takes 2–4 hours | Test cases generated in under 2 minutes |
| Easy to miss edge cases or RBAC scenarios | AI systematically covers all scenario types |
| Inconsistent format across team members | Every output follows the same structured format |
| Hard to import into Zephyr | Output is directly Zephyr-import compatible |

---

## Prerequisites

Before setting up, make sure you have the following installed on your machine:

- **Python 3.9 or later** — [Download from python.org](https://www.python.org/downloads/)
- **Git** — [Download from git-scm.com](https://git-scm.com/downloads)

To verify Python is installed, run:

```bash
python3 --version
```

---

## First-Time Setup

### Step 1 — Get the project

```bash
git clone <repo-url>
cd qa-testcase-generator
```

### Step 2 — Run the setup script

```bash
bash setup.sh
```

This automatically:
- Creates a Python virtual environment (`.venv`)
- Installs all required dependencies
- Creates a `.env` file from the template for you to fill in

### Step 3 — Fill in your credentials

Open the `.env` file in any text editor and fill in your values:

```
ATLASSIAN_BASE_URL=https://your-org.atlassian.net
ATLASSIAN_EMAIL=you@your-org.com
ATLASSIAN_API_TOKEN=<your atlassian token>

LLM_API_URL=https://api.anthropic.com/v1/messages
LLM_API_KEY=<your claude or openai key>
LLM_MODEL=claude-sonnet-4-6
```

> Your `.env` file is listed in `.gitignore` and will never be committed to git. Keep it safe and do not share it in Slack or email.

---

## API Keys — Where to Get Them

### Atlassian API Token

Used to fetch Jira tickets and Confluence pages.

1. Go to [id.atlassian.com/manage-profile/security/api-tokens](https://id.atlassian.com/manage-profile/security/api-tokens)
2. Click **Create API token**
3. Give it a label (e.g. `qa-testcase-generator`)
4. Copy the token — it looks like `ATATT3xFfGF0...`
5. Paste it as `ATLASSIAN_API_TOKEN` in your `.env`

---

### LLM API Key — Two Options

You only need **one** of the following.

#### Option A — Anthropic Claude (Recommended)

Claude Sonnet produces the best quality test cases for this use case.

1. Go to [console.anthropic.com/settings/keys](https://console.anthropic.com/settings/keys)
2. Sign up or log in with your work email
3. Click **Create Key**, give it a name
4. Copy the key — it starts with `sk-ant-api03-...`
5. Add billing at [console.anthropic.com/settings/billing](https://console.anthropic.com/settings/billing) (one run costs ~$0.02–0.05)
6. Set in `.env`:

```
LLM_API_URL=https://api.anthropic.com/v1/messages
LLM_API_KEY=sk-ant-api03-...
LLM_MODEL=claude-sonnet-4-6
```

#### Option B — OpenAI GPT

1. Go to [platform.openai.com/api-keys](https://platform.openai.com/api-keys)
2. Sign in and click **Create new secret key**
3. Copy the key — it starts with `sk-proj-...`
4. Set in `.env`:

```
LLM_API_URL=https://api.openai.com/v1/chat/completions
LLM_API_KEY=sk-proj-...
LLM_MODEL=gpt-4.1
```

---

## Running the Generator

Every time you want to generate test cases, run:

```bash
source .venv/bin/activate
python3 main.py --jira <JIRA-ID>
```

**Example:**

```bash
python3 main.py --jira ES-101720
```

You will see live progress in the terminal:

```
[10:32:01] Fetching Jira issue ES-101720...
[10:32:02] Jira issue fetched (0.8s)
[10:32:02] Title: Select All orders limited to page size on OIQ screen
[10:32:02] Fetching remote links...
[10:32:03] Found 1 remote link(s), 1 Confluence page(s) (0.6s)
[10:32:03] Fetching Confluence page 5621088264...
[10:32:04] Confluence page fetched (0.3s)
[10:32:04] Prompt ready (~8806 tokens). Calling claude-sonnet-4-6... (this usually takes 30-90s)
[10:33:51] LLM response received (107s)
[10:33:51] Done! Generated: output/testcases_ES-101720.csv
[10:33:51] Done! Generated: output/testcases_ES-101720.xlsx
```

Output files are saved in the `output/` folder. Open the `.xlsx` file in Excel.

---

## Available Models

| Provider | Model | Speed | Quality | When to use |
|---|---|---|---|---|
| Claude | `claude-sonnet-4-6` | ~60-110s | Best | Default recommendation |
| Claude | `claude-haiku-4-5` | ~10-20s | Good | Quick drafts |
| OpenAI | `gpt-4.1` | ~45-90s | Great | If you have an OpenAI key |
| OpenAI | `gpt-4o-mini` | ~10-20s | Good | Faster / cheaper alternative |

To switch models, change `LLM_MODEL` (and `LLM_API_URL` / `LLM_API_KEY` if switching provider) in your `.env`.

---

## Project Structure

```
qa-testcase-generator/
├── main.py                    # Main script — fetches data, calls LLM, writes output
├── requirements.txt           # Python dependencies (pinned versions)
├── setup.sh                   # One-click setup script
├── .env                       # Your credentials (never committed)
├── .env.example               # Credential template — safe to share
├── prompts/
│   └── testcase_prompt.txt    # The LLM prompt that drives test case generation
└── output/                    # All generated .csv and .xlsx files land here
```

---

## Troubleshooting

| Error | Cause | Fix |
|---|---|---|
| `python3: command not found` | Python not installed | Install Python 3.9+ from [python.org](https://www.python.org/downloads/) |
| `401 Unauthorized` (Jira) | Wrong email or Atlassian token | Re-check `ATLASSIAN_EMAIL` and `ATLASSIAN_API_TOKEN` in `.env` |
| `404 Not Found` (Jira) | Wrong ticket ID or no access | Verify the Jira key and that your account has access to the project |
| `401 Unauthorized` (LLM) | Wrong API key | For Claude: key must start with `sk-ant-`. For OpenAI: `sk-proj-` |
| `429 Too Many Requests` | Rate limit hit | Script retries automatically with backoff — just wait |
| `KeyError: LLM_API_KEY` | `.env` not filled in | Open `.env` and add your keys, or re-run `bash setup.sh` |
