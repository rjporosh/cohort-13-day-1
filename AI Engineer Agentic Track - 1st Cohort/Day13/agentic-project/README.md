# Employee Management AI Agent

A command-line agent that manages employees in SQLite. An OpenAI model picks from 12 database tools, and a guardrail checks each call before it runs.

## Requirements
- macOS, Python 3.9 or newer
- An OpenAI API key (needed for the app and the live evaluation, not for unit tests)

## Install
```bash
cd /path/to/agentic-project
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## Configure the API key
```bash
cp .env.example .env
open -e .env
```
Replace `your_api_key_here` with your key. Do not share or submit `.env`.

## Database
`company.db` is ready to use: 4 departments and 7 employees. Always run commands from the project folder, because the app opens `company.db` relative to the current folder.

Restore the original data from the backup:
```bash
cp company_backup.db company.db
```
Or recreate it from scratch:
```bash
rm company.db
python -c "import agentic; agentic.initialize_database()"
```
The second command needs the API key in `.env`, because importing `agentic.py` creates the OpenAI client.

## Run
```bash
python agentic.py
```
Examples: `List all employees`, `What is the average salary?`, `CONFIRM DELETE employee 6`. Type `exit` to quit.

## Unit tests
```bash
python -m unittest discover -s tests -v
```
They use temporary databases and a fake model, so they make no API calls and never touch `company.db`.

## Evaluation
```bash
python eval_deterministic.py   # no API calls
python run_evaluation.py       # deterministic + live evaluation; uses API credits
```
See `AGENTIC_EVAL_GUIDE.md` for scoring.

## Known limitation
The guardrail checks salary only when the argument is named `salary`. `update_employee` passes it as `value`, so a negative salary can get through that route.
