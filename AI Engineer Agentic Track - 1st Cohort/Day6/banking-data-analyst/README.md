# BankMind — Single-Agent Banking Data Analyst

A working Python single-agent banking analyst using an LLM tool-calling loop (ReAct style), 13 fixed read-only database tools, and transparent execution events. No model-generated SQL and no arbitrary SQL execution tool are exposed.

> **Database setup note:** The BankDemo SQL setup script was not included with the project request. This repository therefore ships with a self-contained SQLite schema and synthetic sample data so it runs immediately. The database adapter is isolated; see [SQL Server integration](docs/DATABASE.md) to connect the original BankDemo database. Synthetic rows are for development/testing only and are not real customer data.

## Features

- 13 predefined tools: the 10 core tools plus branch-by-account-type, multiple-account customers, and largest transactions.
- Agent chooses tools and their order; tool results drive subsequent calls.
- Sequential and parallel-in-one-turn tool requests; per-account/per-customer fan-out is supported.
- Customer name ambiguity is handled by asking for a customer ID/district choice before sensitive follow-up queries.
- Maximum 8 tool-call rounds, with a no-tools final synthesis after the cap.
- Validated parameters, structured JSON tool results, error handling, no-record handling.
- SQLite connection is opened in read-only/query-only mode by the application.
- Streamlit UI with visible round/tool execution history and a terminal CLI.
- Unit tests cover all 13 tools and validation behavior.

## Quick start

Python 3.10+ recommended.

```bash
python -m venv .venv
# macOS/Linux
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env
python -m banking_agent.seed
```

Edit `.env` and add your API key, then run:

```bash
streamlit run banking_agent/app.py
```

Or use the terminal:

```bash
python -m banking_agent.cli
```

### Local Ollama (optional)

Start Ollama and pull a tool-calling-capable model. Then set in `.env`:

```dotenv
OPENAI_BASE_URL=http://localhost:11434/v1
OPENAI_API_KEY=ollama
LLM_MODEL=qwen2.5:14b
```

Model tool-calling support varies; use a model/server combination that supports the OpenAI Chat Completions tools interface. The agent itself is provider-agnostic through that interface.

## Example questions

- How many customers are registered with the bank?
- Which branch has the highest number of active accounts?
- Show all accounts belonging to Nasrin Akter.
- Show me all accounts belonging to Nasrin Akter and provide the latest five transactions for each account.
- Which account type has the highest total balance? Also identify the branch contributing the most balance to that type.
- Find customers with multiple accounts and identify which have transacted during the last seven days.
- Which transaction type has the highest gross transaction volume in the last 30 days? Show its five largest transactions.

The synthetic seed intentionally contains two customers named **Nasrin Akter**. This exercises the ambiguity/clarification path. Use a district or customer ID to disambiguate.

## Architecture

```text
User → Streamlit / CLI → BankingAgent (LLM tool-calling loop)
                              │
                              ├── tool schemas (fixed allow-list)
                              │
                              └── Tool dispatcher → predefined functions
                                                      │
                                                      └── read-only SQLite adapter → BankDemo tables
```

- `banking_agent/agent.py`: system prompt, model calls, agent loop, round cap, event callbacks.
- `banking_agent/tools.py`: fixed query implementations, input validation and JSON-schema tool definitions.
- `banking_agent/database.py`: read-only SQLite access.
- `banking_agent/seed.py`: reproducible synthetic BankDemo database creator.
- `banking_agent/app.py`: Streamlit chat interface and execution visibility.
- `banking_agent/cli.py`: terminal interface.
- `tests/`: deterministic tests for the database tools.
- `docs/`: design, tool catalog, database integration and scenario test notes.

## Run tests

```bash
python -m unittest discover -s tests -v
```

The unit tests do not require an LLM API key. Agent end-to-end questions require a configured model endpoint.

## Security notes

- The model sees only the declared function schemas; no SQL tool is registered.
- Every SQL statement is static and all user-controlled values are bound parameters.
- Runtime SQLite connections use `mode=ro` and `PRAGMA query_only=ON`.
- Use a dedicated database identity with SELECT-only grants when connecting to a production database.
- Do not expose customer-level information to unauthorized users. Add authentication, authorization, audit retention and masking before production deployment.
- Do not use the synthetic SQLite seed for real banking decisions.
