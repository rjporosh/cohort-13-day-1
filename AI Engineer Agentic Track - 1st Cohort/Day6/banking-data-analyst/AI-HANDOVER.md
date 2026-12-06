# AI Agent Handover — BankMind

## Project state

The single-agent banking data analyst is implemented in Python. It exposes 13 fixed read-only database tools, uses an OpenAI-compatible tool-calling agent loop, provides CLI and Streamlit interfaces, and includes synthetic SQLite data.

## Known input limitation

The exercise refers to a supplied BankDemo database setup script, but no SQL setup script was attached to the build request. The repository currently uses its own SQLite implementation and synthetic data. Do not claim it is already connected to the original BankDemo database. Request the actual SQL script and engine details before implementing a production database adapter.

## Implemented

- 13 predefined database tools and JSON function schemas.
- Static parameterized SQL; no arbitrary SQL tool.
- Read-only SQLite connections and query-only pragma.
- Parameter validation, no-record results, and structured error payloads.
- Single-agent loop with sequential and multi-tool execution.
- Maximum eight tool-call rounds; no-tools synthesis after the cap.
- Customer duplicate-name clarification instructions.
- Transaction gross volume uses `SUM(ABS(TransactionAmount))`.
- Streamlit UI, CLI, execution event visibility.
- 17 automated tests: 14 database-tool tests and 3 mocked agent-loop tests.
- Documentation for architecture, tools, data and scenario acceptance.

## Verification command

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\Activate.ps1
pip install -r requirements.txt
python -m banking_agent.seed
python -m unittest discover -s tests -v
```

Expected: 17 tests pass. Configure `.env` with `OPENAI_API_KEY` and `LLM_MODEL`, then launch:

```bash
streamlit run banking_agent/app.py
```

## Next agent instruction

1. Inspect the repository and run the verification command above.
2. Do not rewrite working agent logic or duplicate the existing 13 tools.
3. If the original BankDemo SQL script is supplied, inspect its exact schema and database engine first. Implement only the required database adapter/query dialect changes while preserving the existing tool interface and result keys.
4. Add integration tests against a disposable copy of that database.
5. Run real end-to-end prompts for all 10 required scenarios using a configured tool-calling model; record model/provider and observed tool traces. Do not fabricate LLM test results.
6. Keep `.env`, credentials, and real customer data out of Git and ZIP deliverables.
