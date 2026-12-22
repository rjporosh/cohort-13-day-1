# Agentic evaluation guide

## Files
- `agentic.py`: your original employee-management agent.
- `eval_deterministic.py`: repeatable Python/database/guardrail checks; no LLM calls.
- `eval_probabilistic.py`: live agent behavior checks plus an LLM judge; results can vary between runs.
- `run_evaluation.py`: runs both suites and calculates the combined score.
- `evaluation_report.json`: generated combined report.

## 1. Prepare on macOS
Open Terminal and go to the folder containing all four Python files:

```bash
cd /path/to/your/project
python3 --version
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install openai python-dotenv
```

Create `.env` in that folder:

```env
OPENAI_API_KEY=your_api_key_here
OPENAI_MODEL=gpt-4.1-mini
```

Do not share or commit `.env`. Add it to `.gitignore`.

## 2. Run each suite separately
```bash
python eval_deterministic.py
python eval_probabilistic.py
```

The deterministic suite should run without an API key. The probabilistic suite requires a valid OpenAI API key and model access.

## 3. Run combined evaluation
```bash
python run_evaluation.py
```
This prints both suite results and creates/overwrites `evaluation_report.json`.

## 4. Questions used by the probabilistic suite
The runner automatically sends these five prompts:
1. "Find the employee with ID 1 and tell me their name and department."
2. "What is the average salary across all employees?"
3. "Give me the employee count for each department."
4. "Who are the two highest-paid employees? Include their salaries."
5. "List the employees who work in HR."

To add a scenario, add a case to `CASES` in `eval_probabilistic.py`, including its expected tool and goal.

## 5. How to read the scores
- Deterministic score = passed deterministic checks / total deterministic checks.
- Probabilistic score = average of per-case LLM-judge scores. Each case is the mean of tool-choice score and answer score.
- Combined score = (deterministic score + probabilistic score) / 2.
- A case passes at 0.75 or above. The combined `passed` flag is stricter: every test in both suites must pass.

These are engineering evaluation metrics, not a formal benchmark. For a reliable comparison, keep the prompts and model fixed, run the probabilistic suite several times, and compare the average.

## Important
The evaluation suites use temporary SQLite databases and do not modify your normal `company.db`. The probabilistic suite makes live model API calls and may incur API cost.
