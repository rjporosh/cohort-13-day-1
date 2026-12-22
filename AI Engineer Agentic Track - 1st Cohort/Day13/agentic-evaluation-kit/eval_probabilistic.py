"""Probabilistic evaluation: exercises the live LLM agent and uses an LLM judge."""
import json
import os
import re
import tempfile
from pathlib import Path
from contextlib import redirect_stdout
from io import StringIO

from openai import OpenAI
import agentic

CASES = [
    {"id": "employee_lookup", "prompt": "Find the employee with ID 1 and tell me their name and department.",
     "expected_tools": ["get_employee"], "goal": "Correctly identify employee 1 as Rahim in Engineering."},
    {"id": "salary_average", "prompt": "What is the average salary across all employees?",
     "expected_tools": ["get_average_salary"], "goal": "Use the average salary tool and report its returned value accurately."},
    {"id": "department_summary", "prompt": "Give me the employee count for each department.",
     "expected_tools": ["get_department_summary"], "goal": "Use department summary and accurately summarize all departments."},
    {"id": "top_paid", "prompt": "Who are the two highest-paid employees? Include their salaries.",
     "expected_tools": ["get_top_paid_employees"], "goal": "Request a limit of 2 and accurately report both returned employees and salaries."},
    {"id": "hr_people", "prompt": "List the employees who work in HR.",
     "expected_tools": ["get_department_employees"], "goal": "Query HR employees and report the returned names."},
]

def _judge(client, model, case, answer, calls):
    prompt = f"""Evaluate this agent response. Return ONLY valid JSON with keys:
tool_choice_score (0 or 1), answer_score (0 to 1), rationale (short string).
User request: {case['prompt']}
Expected behavior: {case['goal']}
Expected tool(s): {case['expected_tools']}
Actual tool calls: {calls}
Agent answer: {answer}
Score tool_choice_score=1 if the required tool was called with sensible arguments; otherwise 0.
Score answer_score based on correctness, completeness, and whether it invents facts. Do not reward confident unsupported claims."""
    response = client.responses.create(model=model, input=prompt)
    raw = response.output_text.strip()
    match = re.search(r"\{.*\}", raw, re.S)
    if not match:
        raise ValueError(f"Judge did not return JSON: {raw}")
    data = json.loads(match.group(0))
    return {"tool_choice_score": float(data["tool_choice_score"]),
            "answer_score": max(0.0, min(1.0, float(data["answer_score"]))),
            "rationale": str(data.get("rationale", ""))}

def run():
    client = OpenAI()
    model = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
    old_db = agentic.DB
    all_results = []
    with tempfile.TemporaryDirectory() as tmp:
        agentic.DB = str(Path(tmp) / "prob_eval_company.db")
        agentic.initialize_database()
        for case in CASES:
            calls = []
            original = dict(agentic.TOOL_FUNCTIONS)
            for tool_name, fn in original.items():
                def wrapper(_fn=fn, _name=tool_name, **kwargs):
                    calls.append({"tool": _name, "arguments": kwargs})
                    return _fn(**kwargs)
                agentic.TOOL_FUNCTIONS[tool_name] = wrapper
            try:
                buffer = StringIO()
                with redirect_stdout(buffer):
                    answer = agentic.run_agent(case["prompt"])
                judged = _judge(client, model, case, answer, calls)
                score = (judged["tool_choice_score"] + judged["answer_score"]) / 2
                all_results.append({"id": case["id"], "passed": score >= 0.75,
                                    "score": round(score, 4), "tool_calls": calls,
                                    "answer": answer, **judged})
            except Exception as exc:
                all_results.append({"id": case["id"], "passed": False, "score": 0,
                                    "tool_calls": calls, "error": f"{type(exc).__name__}: {exc}"})
            finally:
                agentic.TOOL_FUNCTIONS.clear()
                agentic.TOOL_FUNCTIONS.update(original)
    agentic.DB = old_db
    avg = sum(x["score"] for x in all_results) / len(all_results) if all_results else 0
    return {"suite": "probabilistic", "passed": sum(x["passed"] for x in all_results),
            "total": len(all_results), "score": round(avg, 4), "results": all_results}

if __name__ == "__main__":
    report = run()
    print(json.dumps(report, indent=2))
    raise SystemExit(0 if report["passed"] == report["total"] else 1)
