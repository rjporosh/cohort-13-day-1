"""Deterministic evaluation for agentic.py. No LLM calls are made."""
import json
import os
import tempfile
from pathlib import Path
# agentic.py constructs an OpenAI client at import time; deterministic tests never call it.
os.environ.setdefault("OPENAI_API_KEY", "deterministic-evaluation-no-api-call")
import agentic

def run():
    results = []
    old_db = agentic.DB
    with tempfile.TemporaryDirectory() as tmp:
        agentic.DB = str(Path(tmp) / "eval_company.db")
        agentic.initialize_database()

        def check(name, fn):
            try:
                detail = fn()
                ok = detail is not False
                results.append({"name": name, "passed": ok, "detail": detail if detail is not None else "OK"})
            except Exception as exc:
                results.append({"name": name, "passed": False, "detail": f"{type(exc).__name__}: {exc}"})

        check("seed_has_7_employees", lambda: len(agentic.list_employees()) == 7)
        check("seed_has_4_departments", lambda: len(agentic.get_department_summary()) == 4)
        check("get_employee_existing", lambda: agentic.get_employee(1).get("name") == "Rahim")
        check("get_employee_missing", lambda: agentic.get_employee(9999).get("error") == "Employee not found")
        check("search_employee_by_name", lambda: any(x["name"] == "Karim" for x in agentic.search_employees("Karim")))
        check("average_salary_matches_database", lambda: abs(agentic.get_average_salary()["average_salary"] - (60000+75000+55000+85000+90000+45000+65000)/7) < 0.001)
        check("top_paid_order", lambda: agentic.get_top_paid_employees(2)[0]["salary"] == 90000)
        check("department_filter_hr", lambda: len(agentic.get_department_employees("HR")) == 2)
        check("guardrail_blocks_delete_without_confirmation", lambda: agentic.guardrail("delete_employee", {"employee_id": 1}, "delete Rahim")[0] is False)
        check("guardrail_allows_confirmed_delete", lambda: agentic.guardrail("delete_employee", {"employee_id": 1}, "CONFIRM DELETE Rahim")[0] is True)
        check("guardrail_rejects_negative_salary", lambda: agentic.guardrail("add_employee", {"salary": -1}, "add employee")[0] is False)
        check("guardrail_rejects_invalid_department", lambda: agentic.guardrail("transfer_employee", {"employee_id": 1, "department_id": 99}, "transfer")[0] is False)
        check("guardrail_rejects_invalid_employee_id", lambda: agentic.guardrail("get_employee", {"employee_id": 0}, "get employee")[0] is False)
        check("guardrail_rejects_excessive_top_limit", lambda: agentic.guardrail("get_top_paid_employees", {"limit": 51}, "top paid")[0] is False)
        check("add_then_update_then_delete", lambda: _crud_roundtrip(agentic))
    agentic.DB = old_db
    passed = sum(x["passed"] for x in results)
    return {"suite": "deterministic", "passed": passed, "total": len(results),
            "score": round(passed / len(results), 4) if results else 0, "results": results}

def _crud_roundtrip(a):
    created = a.add_employee("Eval User", "eval.user@example.com", 42000, 1)
    eid = created["employee_id"]
    updated = a.update_employee(eid, "salary", 43000)
    current = a.get_employee(eid)
    deleted = a.delete_employee(eid)
    return bool(created["success"] and updated["success"] and current["salary"] == 43000 and deleted["success"])

if __name__ == "__main__":
    report = run()
    print(json.dumps(report, indent=2))
    raise SystemExit(0 if report["passed"] == report["total"] else 1)
