"""Unit tests for agentic.py. No OpenAI API calls; every test uses a temporary database."""
import io
import os
import sqlite3
import sys
import tempfile
import types
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
# agentic.py builds an OpenAI client at import time, so a placeholder key is needed.
os.environ.setdefault("OPENAI_API_KEY", "unit-test-placeholder")
import agentic

SALARIES = [60000, 75000, 55000, 85000, 90000, 45000, 65000]


class DatabaseTestCase(unittest.TestCase):
    """Gives each test a freshly seeded temporary database."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        patcher = mock.patch.object(agentic, "DB", str(Path(tmp.name) / "test.db"))
        patcher.start()
        self.addCleanup(patcher.stop)
        agentic.initialize_database()


class TestReads(DatabaseTestCase):
    def test_list_employees(self):
        rows = agentic.list_employees()
        self.assertEqual(len(rows), 7)
        self.assertEqual(set(rows[0]), {"id", "name", "email", "salary", "department"})

    def test_initialize_twice_does_not_duplicate(self):
        agentic.initialize_database()
        self.assertEqual(len(agentic.list_employees()), 7)

    def test_get_employee(self):
        employee = agentic.get_employee(1)
        self.assertEqual((employee["name"], employee["department"]), ("Rahim", "Engineering"))

    def test_get_employee_invalid_id(self):
        self.assertEqual(agentic.get_employee(9999), {"error": "Employee not found"})

    def test_search_by_name_and_email(self):
        self.assertEqual(agentic.search_employees("Karim")[0]["name"], "Karim")
        self.assertEqual(agentic.search_employees("nadia@")[0]["name"], "Nadia")
        self.assertEqual(agentic.search_employees("nobody"), [])

    def test_department_employees(self):
        names = {r["name"] for r in agentic.get_department_employees("HR")}
        self.assertEqual(names, {"Sumaiya", "Mitu"})
        self.assertEqual(agentic.get_department_employees("Unknown"), [])

    def test_average_salary(self):
        self.assertAlmostEqual(agentic.get_average_salary()["average_salary"], sum(SALARIES) / 7)

    def test_top_paid(self):
        self.assertEqual(agentic.get_top_paid_employees(2),
                         [{"name": "Hasan", "salary": 90000}, {"name": "Nadia", "salary": 85000}])

    def test_department_summary(self):
        summary = {r["department"]: r["employee_count"] for r in agentic.get_department_summary()}
        self.assertEqual(summary, {"Engineering": 3, "HR": 2, "Marketing": 1, "Finance": 1})

    def test_salary_statistics(self):
        stats = agentic.get_salary_statistics()
        self.assertEqual((stats["minimum"], stats["maximum"]), (45000, 90000))
        self.assertAlmostEqual(stats["average"], sum(SALARIES) / 7)


class TestWrites(DatabaseTestCase):
    def test_add_employee(self):
        result = agentic.add_employee("Test User", "test@company.com", 50000, 1)
        self.assertTrue(result["success"])
        self.assertEqual(agentic.get_employee(result["employee_id"])["name"], "Test User")

    def test_add_duplicate_email(self):
        with self.assertRaises(sqlite3.IntegrityError):
            agentic.add_employee("Copy", "rahim@company.com", 50000, 1)

    def test_add_invalid_department(self):
        with self.assertRaises(sqlite3.IntegrityError):
            agentic.add_employee("Test", "test@company.com", 50000, 99)

    def test_update_employee(self):
        self.assertTrue(agentic.update_employee(1, "salary", 61000)["success"])
        self.assertEqual(agentic.get_employee(1)["salary"], 61000)

    def test_update_invalid_field(self):
        self.assertEqual(agentic.update_employee(1, "id", 50), {"error": "Invalid field"})

    def test_update_invalid_id(self):
        result = agentic.update_employee(9999, "name", "Nobody")
        self.assertEqual(result, {"success": False, "message": "Employee not found"})

    def test_delete_employee(self):
        self.assertEqual(agentic.delete_employee(1), {"success": True})
        self.assertIn("error", agentic.get_employee(1))

    def test_delete_invalid_id(self):
        self.assertEqual(agentic.delete_employee(9999), {"success": False})

    def test_transfer_employee(self):
        self.assertTrue(agentic.transfer_employee(1, 2)["success"])
        self.assertEqual(agentic.get_employee(1)["department"], "HR")

    def test_transfer_invalid_department(self):
        with self.assertRaises(sqlite3.IntegrityError):
            agentic.transfer_employee(1, 99)


class TestGuardrail(unittest.TestCase):
    def allowed(self, name, args, query="request"):
        return agentic.guardrail(name, args, query)[0]

    def test_unknown_tool(self):
        self.assertFalse(self.allowed("drop_table", {}))

    def test_delete_needs_confirmation(self):
        self.assertFalse(self.allowed("delete_employee", {"employee_id": 1}, "delete Rahim"))
        self.assertTrue(self.allowed("delete_employee", {"employee_id": 1}, "CONFIRM DELETE 1"))

    def test_salary_range(self):
        for salary in (-1, 10000001):
            self.assertFalse(self.allowed("add_employee", {"salary": salary}))
        for salary in (0, 10000000):
            self.assertTrue(self.allowed("add_employee", {"salary": salary}))

    def test_invalid_employee_id(self):
        for employee_id in (0, -5):
            self.assertFalse(self.allowed("get_employee", {"employee_id": employee_id}))

    def test_invalid_department_id(self):
        self.assertFalse(self.allowed("transfer_employee",
                                      {"employee_id": 1, "department_id": 99}))

    def test_top_limit(self):
        for limit in (0, 51):
            self.assertFalse(self.allowed("get_top_paid_employees", {"limit": limit}))
        for limit in (1, 50):
            self.assertTrue(self.allowed("get_top_paid_employees", {"limit": limit}))


class TestAgentLoop(DatabaseTestCase):
    """Drives run_agent with a fake client in place of OpenAI."""

    def run_with(self, tool_name, arguments, query):
        call = types.SimpleNamespace(type="function_call", name=tool_name,
                                     arguments=arguments, call_id="c1")
        fake = mock.Mock()
        fake.responses.create.side_effect = [
            types.SimpleNamespace(output=[call], output_text=""),
            types.SimpleNamespace(output=[], output_text="done"),
        ]
        with mock.patch.object(agentic, "client", fake), redirect_stdout(io.StringIO()) as out:
            answer = agentic.run_agent(query)
        return answer, out.getvalue()

    def test_tool_is_executed(self):
        answer, log = self.run_with("get_employee", '{"employee_id": 1}', "who is 1?")
        self.assertEqual(answer, "done")
        self.assertIn("Rahim", log)

    def test_unconfirmed_delete_is_blocked(self):
        _, log = self.run_with("delete_employee", '{"employee_id": 1}', "delete 1")
        self.assertIn("blocked_by_guardrail", log)
        self.assertEqual(agentic.get_employee(1)["name"], "Rahim")


if __name__ == "__main__":
    unittest.main()
